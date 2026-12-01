#!/usr/bin/env python3
"""Import Instagram or TikTok CSV/JSON exports into the shared Studio schema."""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from collect_channel_data import classify_videos

_VIEW_RE = re.compile(r"^\s*([\d,.]+)\s*([kmb])?\s*$", re.IGNORECASE)
_MULTIPLIERS = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}

_ALIASES: dict[str, tuple[str, ...]] = {
    "id": ("post id", "id", "video_id", "video id", "aweme_id"),
    "title": ("title", "video title", "name"),
    "caption": ("caption", "description", "post caption"),
    "transcript": ("transcript", "subtitles", "spoken_text"),
    "views": ("views", "plays", "reach", "video views", "video_views", "view_count", "play_count"),
    "duration": ("duration", "duration (sec)", "duration_sec", "length"),
    "date": ("publish time", "date", "upload_date", "created_at", "posted_at", "publish_date"),
    "url": ("permalink", "url", "link", "video_url", "post_url"),
    "channel": ("channel", "account", "username", "author", "account name"),
}


def parse_view_count(raw: Any) -> int:
    """Parse numeric or shorthand view counts like '12,345', '1.234.567', '2.5K', '2,5K', '1.1M'."""
    if raw is None or isinstance(raw, bool):
        return 0
    if isinstance(raw, (int, float)):
        return max(0, int(raw))
    text = str(raw).strip()
    if not text:
        return 0
    match = _VIEW_RE.match(text)
    if not match:
        return 0
    num_str = match.group(1)
    if not any(ch.isdigit() for ch in num_str):
        return 0
    suffix = match.group(2)
    if "," in num_str and "." in num_str:
        if num_str.rfind(",") > num_str.rfind("."):
            num_str = num_str.replace(".", "").replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
    elif "," in num_str:
        if suffix and num_str.count(",") == 1:
            num_str = num_str.replace(",", ".")
        else:
            num_str = num_str.replace(",", "")
    elif num_str.count(".") > 1:
        num_str = num_str.replace(".", "")
    try:
        num = float(num_str)
    except ValueError:
        return 0
    if suffix:
        num *= _MULTIPLIERS[suffix.lower()]
    return max(0, int(round(num)))


def _pick(row_ci: dict[str, Any], field: str) -> Any:
    for alias in _ALIASES[field]:
        if alias in row_ci and row_ci[alias] not in (None, ""):
            return row_ci[alias]
    return ""


def _detect_platform(input_path: Path, rows: list[dict[str, Any]]) -> str:
    name = input_path.name.lower()
    if "tiktok" in name:
        return "tiktok"
    if "instagram" in name or "meta" in name or "ig_" in name:
        return "instagram"
    for row in rows[:5]:
        joined = " ".join(str(v).lower() for v in row.values())
        if "tiktok.com" in joined:
            return "tiktok"
        if "instagram.com" in joined:
            return "instagram"
    return "instagram"


def _normalize_date(raw: Any) -> str:
    text = str(raw or "").strip()
    digits = re.sub(r"\D", "", text)
    return digits[:8] if len(digits) >= 8 else text


def _read_text_with_fallback(input_path: Path) -> str:
    try:
        return input_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return input_path.read_text(encoding="cp1252")


def _load_rows(input_path: Path) -> list[dict[str, Any]]:
    if input_path.suffix.lower() == ".json":
        payload = json.loads(_read_text_with_fallback(input_path))
        if isinstance(payload, list):
            return [r for r in payload if isinstance(r, dict)]
        if isinstance(payload, dict):
            for key in ("videos", "data", "items", "posts"):
                if isinstance(payload.get(key), list):
                    return [r for r in payload[key] if isinstance(r, dict)]
        return []

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            with input_path.open("r", encoding=encoding, newline="") as fh:
                return [dict(row) for row in csv.DictReader(fh)]
        except UnicodeDecodeError:
            if encoding == "cp1252":
                raise
    return []


def import_social_file(input_path: Path, platform: str = "auto") -> dict[str, Any]:
    """Import an Instagram or TikTok CSV/JSON export into the shared schema."""
    rows = _load_rows(input_path)
    source = _detect_platform(input_path, rows) if platform == "auto" else platform

    videos: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        row_ci = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
        transcript_val = str(_pick(row_ci, "transcript")).strip()
        caption_val = str(_pick(row_ci, "caption")).strip()
        title_val = str(_pick(row_ci, "title")).strip()

        if transcript_val:
            transcript, transcript_source = transcript_val, "transcript"
        elif caption_val:
            transcript, transcript_source = caption_val, "caption"
        else:
            transcript, transcript_source = title_val, "title"

        title = title_val or (caption_val[:80] if caption_val else f"Post {idx}")
        duration_raw = _pick(row_ci, "duration")
        try:
            duration = int(float(duration_raw)) if duration_raw != "" else 0
        except (ValueError, TypeError):
            duration = 0

        videos.append(
            {
                "id": str(_pick(row_ci, "id") or f"{source}_{idx}"),
                "title": title,
                "url": str(_pick(row_ci, "url")).strip(),
                "channel": str(_pick(row_ci, "channel")).strip(),
                "view_count": parse_view_count(_pick(row_ci, "views")),
                "duration": duration,
                "upload_date": _normalize_date(_pick(row_ci, "date")),
                "transcript": transcript,
                "transcript_source": transcript_source,
            }
        )

    median, classified = classify_videos(videos)
    for v in classified:
        v["baseline_source"] = "channel_median"

    return {
        "source": source,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "median_views": median,
        "videos": classified,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import Instagram/TikTok CSV or JSON export.")
    parser.add_argument("input_file", help="Path to CSV or JSON export")
    parser.add_argument("--platform", choices=("auto", "instagram", "tiktok"), default="auto")
    parser.add_argument("--mode", choices=("channel", "outliers"), default="channel")
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSON path (default: data/my_channel_data.json or data/niche_90d_outliers.json for outliers)",
    )
    args = parser.parse_args(argv)

    data = import_social_file(Path(args.input_file), platform=args.platform)
    if args.mode == "outliers":
        for v in data["videos"]:
            v["baseline_source"] = "batch_median"

    default_out = "data/niche_90d_outliers.json" if args.mode == "outliers" else "data/my_channel_data.json"
    out_path = Path(args.out or default_out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
