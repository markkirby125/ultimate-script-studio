#!/usr/bin/env python3
"""Analyze channel and niche outlier transcripts to produce a copywriting rulebook and format guide."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "you", "your", "are", "was",
    "were", "have", "has", "had", "not", "but", "from", "they", "them", "their",
    "what", "when", "where", "which", "who", "will", "would", "could", "should",
    "about", "into", "just", "like", "more", "some", "than", "then", "there",
    "these", "those", "very", "here", "how", "why", "all", "any", "can", "did",
    "does", "doing", "done", "each", "even", "get", "got", "going", "gonna",
    "hey", "him", "his", "her", "its", "let", "make", "much", "now", "off",
    "one", "only", "our", "out", "over", "really", "right", "said", "same",
    "see", "she", "still", "such", "take", "thing", "things", "think", "time",
    "today", "too", "two", "use", "using", "want", "wanted", "way", "well",
    "while", "with", "without", "yes", "yet", "channel", "video", "videos",
}

HOOK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("This is how...", re.compile(r"^this is how\b", re.I)),
    ("Here's how...", re.compile(r"^(?:here's|here is) how\b", re.I)),
    (
        "Contrarian / Pattern Interrupt",
        re.compile(r"\b(?:stop|wrong|lie|myth|never|don't|forget|everyone thinks|nobody tells)\b", re.I),
    ),
    (
        "Direct Question",
        re.compile(r"(?:\?$|\b(?:why|how|what|have you|do you|did you|ever wonder)\b.*\?)", re.I),
    ),
    ("Numbered / Stat Hook", re.compile(r"\b\d+(?:%|x|k|m|\+)?\b", re.I)),
]

MECHANISM_RE = re.compile(
    r"\b(?:concept|method|framework|rule|system|loop|effect|formula|protocol|"
    r"principle|model|strategy|engine|matrix|ladder|flywheel)\b",
    re.I,
)

ARCHETYPES = (
    "Breakdown",
    "Listicle",
    "Sequential Tutorial",
    "Case Study / Teardown",
    "Myth vs. Reality",
)


def _split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]


def _tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z]{3,}", (text or "").lower()) if w not in STOPWORDS]


def _pct(count: int, total: int) -> str:
    if total <= 0:
        return "N/A"
    return f"{round(100 * count / total)}%"


def _rhythm_stats(videos: list[dict[str, Any]]) -> dict[str, Any]:
    lengths: list[int] = []
    for v in videos:
        for s in _split_sentences(str(v.get("transcript") or "")):
            wc = len(re.findall(r"\b\w+\b", s))
            if wc > 0:
                lengths.append(wc)
    total = len(lengths)
    if total == 0:
        return {"avg": 0.0, "short": "N/A", "medium": "N/A", "long": "N/A", "total": 0}
    short = sum(1 for n in lengths if n <= 7)
    medium = sum(1 for n in lengths if 8 <= n <= 15)
    long_ = sum(1 for n in lengths if n >= 16)
    return {
        "avg": sum(lengths) / total,
        "short": _pct(short, total),
        "medium": _pct(medium, total),
        "long": _pct(long_, total),
        "total": total,
    }


def _mechanism_rate(videos: list[dict[str, Any]]) -> tuple[int, int]:
    hits = 0
    for v in videos:
        first_three = " ".join(_split_sentences(str(v.get("transcript") or ""))[:3])
        if MECHANISM_RE.search(first_three):
            hits += 1
    return hits, len(videos)


def _word_rates(videos: list[dict[str, Any]]) -> tuple[Counter[str], int]:
    counts: Counter[str] = Counter()
    for v in videos:
        counts.update(_tokenize(str(v.get("transcript") or "")))
    return counts, sum(counts.values())


def extract_rulebook(channel_data: dict[str, Any]) -> str:
    """Compare breakout vs underperformer videos and generate copywriting_rulebook.md."""
    videos = list(channel_data.get("videos") or [])
    breakouts = [v for v in videos if v.get("performance_tier") == "breakout"]
    underperformers = [v for v in videos if v.get("performance_tier") == "underperformer"]

    lines: list[str] = [
        "# Copywriting Rulebook",
        "",
        f"- Source: `{channel_data.get('source', 'unknown')}`",
        f"- Median views: `{channel_data.get('median_views', 0)}`",
        f"- Sample: `{len(breakouts)}` breakouts vs `{len(underperformers)}` underperformers",
        "",
    ]

    if not breakouts:
        lines.append("> Note: No breakout videos found in this dataset; breakout comparisons are marked N/A.")
        lines.append("")
    if not underperformers:
        lines.append("> Note: No underperformer videos found in this dataset; underperformer comparisons are marked N/A.")
        lines.append("")

    # 1. Opening Hook Patterns
    lines.extend([
        "## Opening Hook Patterns",
        "",
        "| Hook Pattern | Breakouts | Underperformers |",
        "| :--- | :---: | :---: |",
    ])
    for label, pattern in HOOK_PATTERNS:
        b_hits = sum(
            1
            for v in breakouts
            if pattern.search((_split_sentences(str(v.get("transcript") or "")) or [""])[0])
        )
        u_hits = sum(
            1
            for v in underperformers
            if pattern.search((_split_sentences(str(v.get("transcript") or "")) or [""])[0])
        )
        lines.append(f"| {label} | {_pct(b_hits, len(breakouts))} | {_pct(u_hits, len(underperformers))} |")
    lines.append("")

    # 2. Time-to-Named-Mechanism
    b_mech, b_tot = _mechanism_rate(breakouts)
    u_mech, u_tot = _mechanism_rate(underperformers)
    lines.extend([
        "## Time-to-Named-Mechanism",
        "",
        "Percentage of scripts naming a proprietary concept/method/framework/rule/system/loop/effect/formula/protocol within the first 3 sentences:",
        "",
        f"- Breakouts: **{_pct(b_mech, b_tot)}** ({b_mech}/{b_tot})",
        f"- Underperformers: **{_pct(u_mech, u_tot)}** ({u_mech}/{u_tot})",
        "",
    ])

    # 3. Sentence Rhythm Profile
    b_rhythm = _rhythm_stats(breakouts)
    u_rhythm = _rhythm_stats(underperformers)
    lines.extend([
        "## Sentence Rhythm Profile",
        "",
        "| Tier | Avg Words / Sentence | Short (1-7w) | Medium (8-15w) | Long (16+w) |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| Breakouts | {b_rhythm['avg']:.1f} | {b_rhythm['short']} | {b_rhythm['medium']} | {b_rhythm['long']} |",
        f"| Underperformers | {u_rhythm['avg']:.1f} | {u_rhythm['short']} | {u_rhythm['medium']} | {u_rhythm['long']} |",
        "",
    ])

    # 4. Power Words & Anti-Words
    b_counts, b_words = _word_rates(breakouts)
    u_counts, u_words = _word_rates(underperformers)
    all_words = set(b_counts) | set(u_counts)

    scored_power: list[tuple[float, str]] = []
    scored_anti: list[tuple[float, str]] = []
    if breakouts:
        for word in sorted(all_words):
            b_rate = (b_counts[word] / b_words) if b_words else 0.0
            u_rate = (u_counts[word] / u_words) if u_words else 0.0
            diff = b_rate - u_rate
            if b_counts[word] > 0 and diff > 0:
                scored_power.append((diff, word))
            elif u_counts[word] > 0 and diff < 0:
                scored_anti.append((-diff, word))

    scored_power.sort(key=lambda item: (-item[0], item[1]))
    scored_anti.sort(key=lambda item: (-item[0], item[1]))

    power_words = [w for _, w in scored_power[:10]]
    anti_words = [w for _, w in scored_anti[:10]]

    lines.append("## Power Words")
    lines.append("")
    if power_words:
        lines.extend(f"- {w}" for w in power_words)
    else:
        lines.append("- None identified")
    lines.append("")

    lines.append("## Anti-Words")
    lines.append("")
    if not breakouts:
        lines.append("> Note: Breakouts are required to compute differential anti-words.")
    elif anti_words:
        lines.extend(f"- {w}" for w in anti_words)
    else:
        lines.append("- None identified")
    lines.append("")

    return "\n".join(lines)


def classify_archetype(title: str, transcript: str) -> str:
    """Deterministically classify a script into one of 5 niche archetypes."""
    title_l = (title or "").lower()
    sample = f"{title_l} {(transcript or '')[:500].lower()}"

    if re.search(
        r"\b(?:myth|wrong|lie|lies|misconception|stop believing|vs\.?\s*reality|actually wrong|truth about)\b",
        sample,
    ):
        return "Myth vs. Reality"

    if re.search(
        r"\b(?:case study|teardown|audit|audited|empire|behind the scenes)\b|\bhow\s+\w+\s+(?:built|grew|made)\b|\$\d+",
        sample,
    ):
        return "Case Study / Teardown"

    if re.search(
        r"\b(?:step by step|step\s+1|tutorial|walkthrough|beginner'?s?\s+guide)\b|^how to\b",
        sample,
    ):
        return "Sequential Tutorial"

    if re.search(
        r"\b(?:\d+\s+(?:ways|tips|tricks|hooks|mistakes|things|reasons|habits|steps|tools|rules|secrets|ideas|viral)|top\s+\d+|number\s+1)\b",
        sample,
    ):
        return "Listicle"

    return "Breakdown"


def extract_format_guide(outliers_data: dict[str, Any]) -> str:
    """Classify 90-day niche outliers, rank dominant format, and pick top structural reference."""
    all_videos = list(outliers_data.get("videos") or [])
    breakouts = [v for v in all_videos if v.get("performance_tier") == "breakout"]
    used_fallback = bool(all_videos) and not breakouts
    videos = breakouts if breakouts else all_videos

    lines: list[str] = [
        "# 90-Day Niche Format Guide",
        "",
        f"- Source: `{outliers_data.get('source', 'unknown')}`",
        f"- Outliers analyzed: `{len(videos)}`",
        "",
    ]

    if not videos:
        lines.append("> Note: No 90-day outlier videos found in this dataset.")
        lines.append("")
        return "\n".join(lines)

    if used_fallback:
        lines.append(
            f"> Warning: No breakout videos found in this dataset; falling back to all {len(videos)} videos."
        )
        lines.append("")

    buckets: dict[str, list[dict[str, Any]]] = {a: [] for a in ARCHETYPES}
    for v in videos:
        archetype = classify_archetype(str(v.get("title") or ""), str(v.get("transcript") or ""))
        buckets[archetype].append(v)

    def _avg_ratio(items: list[dict[str, Any]]) -> float:
        if not items:
            return 0.0
        return sum(float(x.get("median_ratio") or 0.0) for x in items) / len(items)

    ranked = sorted(
        ARCHETYPES,
        key=lambda a: (-len(buckets[a]), -_avg_ratio(buckets[a]), a),
    )
    dominant = ranked[0]

    lines.extend([
        "## Archetype Ranking",
        "",
        "| Rank | Archetype | Count | Share | Avg Median Ratio |",
        "| :---: | :--- | :---: | :---: | :---: |",
    ])
    for idx, archetype in enumerate(ranked, start=1):
        items = buckets[archetype]
        lines.append(
            f"| {idx} | {archetype} | {len(items)} | {_pct(len(items), len(videos))} | {_avg_ratio(items):.2f}x |"
        )
    lines.append("")

    dominant_videos = buckets[dominant]
    top_video = max(
        dominant_videos,
        key=lambda v: (float(v.get("median_ratio") or 0.0), int(v.get("view_count") or 0)),
    )
    excerpt_sentences = _split_sentences(str(top_video.get("transcript") or ""))[:5]
    excerpt = " ".join(excerpt_sentences) if excerpt_sentences else "(No transcript available)"

    lines.extend([
        f"## Dominant 90-Day Format: {dominant}",
        "",
        "## Structural Reference Template",
        "",
        f"- **Title**: {top_video.get('title', 'Untitled')}",
        f"- **Channel**: {top_video.get('channel', 'Unknown')}",
        f"- **Views**: {int(top_video.get('view_count') or 0):,}",
        f"- **Median Ratio**: {float(top_video.get('median_ratio') or 0.0):.2f}x",
        "",
        "### Opening & Structural Excerpt",
        "",
        f"> {excerpt}",
        "",
    ])

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate copywriting rulebook and 90-day format guide.")
    parser.add_argument("--channel-data", default="data/my_channel_data.json", help="Path to channel data JSON")
    parser.add_argument("--outliers-data", default="data/niche_90d_outliers.json", help="Path to 90-day outliers JSON")
    parser.add_argument("--out-dir", default="data", help="Directory to write generated markdown files")
    args = parser.parse_args(argv)

    channel_path = Path(args.channel_data)
    outliers_path = Path(args.outliers_data)
    if not channel_path.exists() and not outliers_path.exists():
        print(
            f"Error: Neither {channel_path} nor {outliers_path} exists.",
            file=sys.stderr,
        )
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if channel_path.exists():
        channel_data = json.loads(channel_path.read_text(encoding="utf-8"))
        rulebook_path = out_dir / "copywriting_rulebook.md"
        rulebook_path.write_text(extract_rulebook(channel_data), encoding="utf-8")

    if outliers_path.exists():
        outliers_data = json.loads(outliers_path.read_text(encoding="utf-8"))
        guide_path = out_dir / "format_guide.md"
        guide_path.write_text(extract_format_guide(outliers_data), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
