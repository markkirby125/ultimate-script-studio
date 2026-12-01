#!/usr/bin/env python3
"""Collect YouTube channel and niche outlier data via yt-dlp."""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_TIMESTAMP_RE = re.compile(r"^(?:\d{2}:)?\d{2}:\d{2}\.\d{3}\s+-->\s+(?:\d{2}:)?\d{2}:\d{2}\.\d{3}")
_TAG_RE = re.compile(r"<[^>]+>")


def parse_vtt(vtt_text: str) -> str:
    """Strip WebVTT headers, timestamps, tags, and rolling duplicate lines."""
    lines: list[str] = []
    skip_block = False
    for raw_line in vtt_text.splitlines():
        line = raw_line.strip()
        if not line:
            skip_block = False
            continue
        if line.startswith(("NOTE", "STYLE")):
            skip_block = True
            continue
        if skip_block or line.startswith(("WEBVTT", "Kind:", "Language:")):
            continue
        if _TIMESTAMP_RE.match(line) or line.isdigit():
            continue
        cleaned = html.unescape(_TAG_RE.sub("", line))
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned:
            continue
        if lines and cleaned == lines[-1]:
            continue
        lines.append(cleaned)
    return " ".join(lines)


def classify_videos(
    videos: list[dict[str, Any]],
    breakout_mult: float = 3.0,
) -> tuple[float, list[dict[str, Any]]]:
    """Classify videos against their median view count."""
    if not videos:
        return 0.0, []

    views = [int(v.get("view_count") or 0) for v in videos]
    median = float(statistics.median(views))

    classified: list[dict[str, Any]] = []
    for video in videos:
        item = dict(video)
        vc = int(item.get("view_count") or 0)
        ratio = round(vc / median, 2) if median > 0 else 0.0
        if median > 0 and ratio >= breakout_mult:
            tier = "breakout"
        elif median > 0 and ratio >= 1.0:
            tier = "baseline"
        else:
            tier = "underperformer"
        item["median_ratio"] = ratio
        item["performance_tier"] = tier
        classified.append(item)

    return median, classified


def _normalize_channel_url(handle_or_url: str, tab: str = "shorts") -> str:
    value = handle_or_url.strip()
    if value.startswith(("http://", "https://")):
        return value
    if not value.startswith("@"):
        value = f"@{value}"
    return f"https://www.youtube.com/{value}/{tab}"


def _run_ytdlp_json(target: str, limit: int) -> list[dict[str, Any]]:
    cmd = [
        "yt-dlp",
        "--flat-playlist",
        "--dump-json",
        "--playlist-end",
        str(limit),
        "--no-warnings",
        "--",
        target,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    except subprocess.TimeoutExpired:
        print(f"Warning: yt-dlp timed out after 60s for {target}", file=sys.stderr)
        return []
    if proc.returncode != 0:
        err = (proc.stderr or "").strip().splitlines()[-1:]
        print(
            f"Warning: yt-dlp exited {proc.returncode} for {target}: {' '.join(err)}",
            file=sys.stderr,
        )
    entries: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def _fetch_transcript(
    url: str,
    title: str,
    need_metadata: bool = False,
) -> tuple[str, str, int | None]:
    with tempfile.TemporaryDirectory() as tmpdir:
        out_tmpl = str(Path(tmpdir) / "%(id)s.%(ext)s")
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang",
            "en,en-US,en.*",
            "--sub-format",
            "vtt",
            "--no-warnings",
            "-o",
            out_tmpl,
        ]
        if need_metadata:
            cmd.append("--write-info-json")
        cmd.extend(["--", url])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
        except subprocess.TimeoutExpired:
            print(f"Warning: yt-dlp transcript fetch timed out after 60s for {url}", file=sys.stderr)
            return title, "title", None
        if proc.returncode != 0:
            err = (proc.stderr or "").strip().splitlines()[-1:]
            print(
                f"Warning: yt-dlp transcript fetch exited {proc.returncode} for {url}: {' '.join(err)}",
                file=sys.stderr,
            )

        meta_view_count: int | None = None
        if need_metadata:
            info_files = sorted(Path(tmpdir).glob("*.info.json"))
            if info_files:
                try:
                    info = json.loads(info_files[0].read_text(encoding="utf-8", errors="replace"))
                    if info.get("view_count") is not None:
                        meta_view_count = int(info["view_count"])
                except (json.JSONDecodeError, ValueError, TypeError):
                    pass

        vtt_files = sorted(Path(tmpdir).glob("*.vtt"))
        if vtt_files:
            text = parse_vtt(vtt_files[0].read_text(encoding="utf-8", errors="replace"))
            if text:
                return text, "vtt", meta_view_count
        return title, "title", meta_view_count


def _entry_to_video(entry: dict[str, Any], fetch_subs: bool = True) -> dict[str, Any]:
    vid = str(entry.get("id") or "")
    title = str(entry.get("title") or "").strip()
    url = str(entry.get("webpage_url") or entry.get("url") or "")
    if url and not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={vid or url}"
    elif not url and vid:
        url = f"https://www.youtube.com/watch?v={vid}"

    raw_vc = entry.get("view_count")
    if fetch_subs and url:
        transcript, transcript_source, meta_vc = _fetch_transcript(
            url, title, need_metadata=(raw_vc is None)
        )
    else:
        transcript, transcript_source, meta_vc = title, "title", None

    view_count = int(raw_vc) if raw_vc is not None else int(meta_vc or 0)
    return {
        "id": vid,
        "title": title,
        "url": url,
        "channel": str(entry.get("channel") or entry.get("uploader") or ""),
        "channel_url": str(entry.get("channel_url") or entry.get("uploader_url") or ""),
        "view_count": view_count,
        "duration": int(entry.get("duration") or 0),
        "upload_date": str(entry.get("upload_date") or ""),
        "transcript": transcript,
        "transcript_source": transcript_source,
    }


def _collect_channel(handle_or_url: str, limit: int, tab: str = "shorts") -> dict[str, Any]:
    entries = _run_ytdlp_json(_normalize_channel_url(handle_or_url, tab=tab), limit)
    raw_videos = [_entry_to_video(e, fetch_subs=True) for e in entries]
    median, classified = classify_videos(raw_videos)
    for v in classified:
        v.pop("channel_url", None)
        v["baseline_source"] = "channel_median"
    return {
        "source": "youtube",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "median_views": median,
        "videos": classified,
    }


def _collect_niche(
    keywords: list[str],
    limit: int,
    days: int,
    max_duration: int = 180,
    strict_dates: bool = False,
) -> dict[str, Any]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d")
    seen: set[str] = set()
    raw_videos: list[dict[str, Any]] = []

    for kw in keywords:
        entries = _run_ytdlp_json(f"ytsearch{limit}:{kw}", limit)
        for entry in entries:
            vid = str(entry.get("id") or "")
            if not vid or vid in seen:
                continue
            upload_date = str(entry.get("upload_date") or "")
            if upload_date and upload_date < cutoff:
                continue
            if strict_dates and not upload_date:
                continue
            duration = entry.get("duration")
            if max_duration > 0 and duration is not None and int(duration) > max_duration:
                continue
            seen.add(vid)
            raw_videos.append(_entry_to_video(entry, fetch_subs=True))

    batch_median, _ = classify_videos(raw_videos)
    channel_median_cache: dict[str, float | None] = {}
    results: list[dict[str, Any]] = []

    for video in raw_videos:
        ch_url = video.pop("channel_url", "")
        host_median: float | None = None
        if ch_url:
            if ch_url not in channel_median_cache:
                ch_entries = _run_ytdlp_json(ch_url, 15)
                ch_views = [int(e.get("view_count") or 0) for e in ch_entries if e.get("view_count")]
                channel_median_cache[ch_url] = float(statistics.median(ch_views)) if ch_views else None
            host_median = channel_median_cache[ch_url]

        baseline = host_median if (host_median and host_median > 0) else batch_median
        baseline_source = "channel_median" if (host_median and host_median > 0) else "batch_median"
        vc = int(video.get("view_count") or 0)
        ratio = round(vc / baseline, 2) if baseline > 0 else 0.0
        if baseline > 0 and ratio >= 3.0:
            tier = "breakout"
        elif baseline > 0 and ratio >= 1.0:
            tier = "baseline"
        else:
            tier = "underperformer"

        video["median_ratio"] = ratio
        video["performance_tier"] = tier
        video["baseline_source"] = baseline_source
        results.append(video)

    return {
        "source": "youtube",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "median_views": batch_median,
        "videos": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect YouTube channel and niche data.")
    parser.add_argument("--my-channel", help="YouTube channel handle or URL")
    parser.add_argument("--tab", choices=("shorts", "videos"), default="shorts", help="Channel tab to collect (default: shorts)")
    parser.add_argument("--niche-keywords", help="Comma-separated niche search keywords")
    parser.add_argument("--limit", type=int, default=30, help="Max videos per query (default: 30)")
    parser.add_argument("--days", type=int, default=90, help="Recency window in days (default: 90)")
    parser.add_argument("--max-duration", type=int, default=180, help="Max duration in seconds for niche mode (default: 180; 0 to disable)")
    parser.add_argument("--strict-dates", action="store_true", help="Skip niche videos with unknown upload_date")
    parser.add_argument("--out-dir", default="data", help="Output directory (default: data)")
    args = parser.parse_args(argv)

    if not args.my_channel and not args.niche_keywords:
        parser.error("Provide --my-channel and/or --niche-keywords")
    if not shutil.which("yt-dlp"):
        raise SystemExit("yt-dlp is required on PATH")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.my_channel:
        data = _collect_channel(args.my_channel, args.limit, tab=args.tab)
        (out_dir / "my_channel_data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    if args.niche_keywords:
        keywords = [k.strip() for k in args.niche_keywords.split(",") if k.strip()]
        data = _collect_niche(
            keywords,
            args.limit,
            args.days,
            max_duration=args.max_duration,
            strict_dates=args.strict_dates,
        )
        (out_dir / "niche_90d_outliers.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
