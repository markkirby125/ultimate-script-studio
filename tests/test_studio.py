from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = (
    Path(__file__).resolve().parent.parent
    / ".agents"
    / "skills"
    / "ultimate-script-studio"
    / "scripts"
)
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from collect_channel_data import classify_videos, parse_vtt
from import_social_csv import import_social_file, parse_view_count
from analyze_patterns import (
    classify_archetype,
    extract_format_guide,
    extract_rulebook,
)
from audit_script import audit_text, load_rulebook_anti_words


def test_parse_vtt_rolling_captions_and_tags() -> None:
    vtt = """WEBVTT
Kind: captions
Language: en

00:00:00.000 --> 00:00:02.000 align:start position:0%
Stop scrolling<00:00:00.800><c> right now.</c>

00:00:02.000 --> 00:00:04.000 align:start position:0%
Stop scrolling right now.
Here is the <c>real</c> hook.

00:00:04.000 --> 00:00:06.000
Here is the real hook.
Watch till the end &amp; subscribe.
"""
    assert (
        parse_vtt(vtt)
        == "Stop scrolling right now. Here is the real hook. Watch till the end & subscribe."
    )


def test_classify_videos_tiers() -> None:
    videos = [
        {"id": "1", "title": "Low", "view_count": 2000},
        {"id": "2", "title": "Mid1", "view_count": 10000},
        {"id": "3", "title": "Mid2", "view_count": 10000},
        {"id": "4", "title": "Border", "view_count": 30000},
        {"id": "5", "title": "Hit", "view_count": 45000},
    ]
    median, classified = classify_videos(videos, breakout_mult=3.0)
    assert median == 10000.0
    by_id = {v["id"]: v for v in classified}
    assert by_id["1"]["performance_tier"] == "underperformer"
    assert by_id["1"]["median_ratio"] == pytest.approx(0.2)
    assert by_id["2"]["performance_tier"] == "baseline"
    assert by_id["2"]["median_ratio"] == pytest.approx(1.0)
    assert by_id["4"]["performance_tier"] == "breakout"
    assert by_id["4"]["median_ratio"] == pytest.approx(3.0)
    assert by_id["5"]["performance_tier"] == "breakout"
    assert by_id["5"]["median_ratio"] == pytest.approx(4.5)


def test_classify_videos_zero_median_and_empty() -> None:
    assert classify_videos([]) == (0.0, [])

    zeros = [
        {"id": "a", "view_count": 0},
        {"id": "b", "view_count": 0},
    ]
    median, classified = classify_videos(zeros)
    assert median == 0.0
    assert all(v["median_ratio"] == 0.0 for v in classified)
    assert all(v["performance_tier"] == "underperformer" for v in classified)


def test_parse_view_count() -> None:
    assert parse_view_count(12345) == 12345
    assert parse_view_count(12345.7) == 12345
    assert parse_view_count("12,345") == 12345
    assert parse_view_count("2.5K") == 2500
    assert parse_view_count("1.1M") == 1_100_000
    assert parse_view_count("") == 0
    assert parse_view_count(None) == 0


def test_import_social_file_instagram_csv(tmp_path: Path) -> None:
    csv_path = tmp_path / "instagram_export.csv"
    csv_content = (
        "Post ID,Description,Publish time,Plays,Duration (sec),Permalink\n"
        'ig1,"Hook about lighting",2026-11-10,"12,400",45,https://instagram.com/reel/1\n'
        'ig2,"Quick editing tip",2026-11-12,"2.5K",30,https://instagram.com/reel/2\n'
        'ig3,"Viral studio breakdown",2026-11-15,"1.1M",58,https://instagram.com/reel/3\n'
    )
    csv_path.write_text(csv_content, encoding="utf-8-sig")

    result = import_social_file(csv_path, platform="auto")
    assert result["source"] == "instagram"
    assert "collected_at" in result
    assert result["median_views"] == 12400.0
    assert len(result["videos"]) == 3

    by_id = {v["id"]: v for v in result["videos"]}
    assert by_id["ig1"]["view_count"] == 12400
    assert by_id["ig1"]["performance_tier"] == "baseline"
    assert by_id["ig1"]["transcript"] == "Hook about lighting"
    assert by_id["ig1"]["transcript_source"] == "caption"
    assert by_id["ig1"]["baseline_source"] == "channel_median"

    assert by_id["ig2"]["view_count"] == 2500
    assert by_id["ig2"]["performance_tier"] == "underperformer"

    assert by_id["ig3"]["view_count"] == 1_100_000
    assert by_id["ig3"]["performance_tier"] == "breakout"


def test_import_social_file_tiktok_json(tmp_path: Path) -> None:
    json_path = tmp_path / "tiktok_studio.json"
    payload = [
        {
            "id": "tt1",
            "title": "Camera setup",
            "video views": "5.2K",
            "transcript": "Full spoken script here",
            "duration": 42,
            "date": "2026-11-14",
            "url": "https://tiktok.com/@creator/video/1",
        },
        {
            "id": "tt2",
            "title": "Audio trick",
            "video views": "5000",
            "duration": 25,
            "date": "2026-11-15",
            "url": "https://tiktok.com/@creator/video/2",
        },
        {
            "id": "tt3",
            "title": "Breakout story",
            "video views": "25K",
            "caption": "Caption fallback text",
            "duration": 60,
            "date": "2026-11-16",
            "url": "https://tiktok.com/@creator/video/3",
        },
    ]
    json_path.write_text(json.dumps(payload), encoding="utf-8")

    result = import_social_file(json_path, platform="auto")
    assert result["source"] == "tiktok"
    assert result["median_views"] == 5200.0
    by_id = {v["id"]: v for v in result["videos"]}

    assert by_id["tt1"]["transcript"] == "Full spoken script here"
    assert by_id["tt1"]["transcript_source"] == "transcript"
    assert by_id["tt1"]["performance_tier"] == "baseline"

    assert by_id["tt2"]["transcript"] == "Audio trick"
    assert by_id["tt2"]["transcript_source"] == "title"
    assert by_id["tt2"]["performance_tier"] == "underperformer"

    assert by_id["tt3"]["transcript"] == "Caption fallback text"
    assert by_id["tt3"]["transcript_source"] == "caption"
    assert by_id["tt3"]["performance_tier"] == "breakout"


def test_extract_rulebook_compares_breakouts_vs_underperformers() -> None:
    channel_data = {
        "source": "youtube",
        "collected_at": "2026-12-01T00:00:00Z",
        "median_views": 10000.0,
        "videos": [
            {
                "id": "b1",
                "title": "Breakout 1",
                "view_count": 50000,
                "performance_tier": "breakout",
                "transcript": (
                    "This is how you double retention using the Ladder Framework. "
                    "Short hooks win fast. "
                    "Cut fluff immediately and build relentless curiosity every single beat."
                ),
            },
            {
                "id": "b2",
                "title": "Breakout 2",
                "view_count": 40000,
                "performance_tier": "breakout",
                "transcript": (
                    "Here's how top creators engineer viral retention with the Flywheel Loop. "
                    "Keep sentences punchy. "
                    "Curiosity drives watchtime."
                ),
            },
            {
                "id": "u1",
                "title": "Under 1",
                "view_count": 1500,
                "performance_tier": "underperformer",
                "transcript": (
                    "Hey guys welcome back to my channel today we are going to talk about some general thoughts "
                    "that might be somewhat helpful if you have extra time to listen to this long rambling intro. "
                    "Basically I just wanted to share a boring update about miscellaneous stuff."
                ),
            },
            {
                "id": "u2",
                "title": "Under 2",
                "view_count": 2000,
                "performance_tier": "underperformer",
                "transcript": (
                    "So today I basically wanted to talk about boring miscellaneous updates and general thoughts "
                    "that nobody really asked for in a very long winding sentence without any hook."
                ),
            },
        ],
    }

    md = extract_rulebook(channel_data)
    assert "## Opening Hook Patterns" in md
    assert "## Time-to-Named-Mechanism" in md
    assert "100%" in md  # breakouts naming mechanism
    assert "## Sentence Rhythm Profile" in md
    assert "## Power Words" in md
    assert "## Anti-Words" in md
    assert "- " in md.split("## Anti-Words", 1)[1]


def test_extract_rulebook_handles_empty_breakouts() -> None:
    channel_data = {
        "source": "youtube",
        "collected_at": "2026-12-01T00:00:00Z",
        "median_views": 5000.0,
        "videos": [
            {
                "id": "u1",
                "title": "Under 1",
                "view_count": 1000,
                "performance_tier": "underperformer",
                "transcript": "Welcome back guys. Today we chat about random stuff.",
            }
        ],
    }

    md = extract_rulebook(channel_data)
    assert "No breakout videos" in md
    assert "## Anti-Words" in md


def test_extract_format_guide_ranks_archetypes() -> None:
    assert (
        classify_archetype("7 Hooks That Double Views", "Number 1 is curiosity. Number 2 is contrast.")
        == "Listicle"
    )
    assert (
        classify_archetype("How to Edit Faster Step by Step", "Step 1 open your editor. Step 2 cut silences.")
        == "Sequential Tutorial"
    )
    assert (
        classify_archetype("Why Everything You Know About SEO Is Wrong", "Most people believe a myth, but in reality...")
        == "Myth vs. Reality"
    )
    assert (
        classify_archetype("How MrBeast Built a $1B Empire (Case Study)", "We audited his exact revenue teardown.")
        == "Case Study / Teardown"
    )
    assert (
        classify_archetype("The Hidden Psychology of Viral Hooks", "Let's break down why this works.")
        == "Breakdown"
    )

    outliers_data = {
        "source": "youtube",
        "collected_at": "2026-12-01T00:00:00Z",
        "median_views": 20000.0,
        "videos": [
            {
                "id": "o1",
                "title": "5 Editing Tricks That 10x Retention",
                "channel": "CreatorA",
                "view_count": 120000,
                "median_ratio": 6.0,
                "performance_tier": "breakout",
                "transcript": "Here are 5 editing tricks. First, cut dead air. Second, use pattern interrupts.",
            },
            {
                "id": "o2",
                "title": "7 Viral Hooks You Must Steal",
                "channel": "CreatorB",
                "view_count": 250000,
                "median_ratio": 12.5,
                "performance_tier": "breakout",
                "transcript": "These 7 hooks print views. Number 1 is the contrarian opener. Number 2 is the loop.",
            },
            {
                "id": "o3",
                "title": "How to Film Crisp Audio Step by Step",
                "channel": "CreatorC",
                "view_count": 90000,
                "median_ratio": 4.5,
                "performance_tier": "breakout",
                "transcript": "Step 1 place the mic close. Step 2 set gain to -12dB.",
            },
        ],
    }

    guide = extract_format_guide(outliers_data)
    assert "Listicle" in guide
    assert "7 Viral Hooks You Must Steal" in guide
    assert "CreatorB" in guide
    assert "Structural Reference Template" in guide


def test_audit_flawed_script_flags_exact_defects() -> None:
    flawed = (
        "Hey guys welcome back today we're going to talk about cameras and general thoughts on filming videos.\n"
        "You can film videos with a camera.\n"
        "Lighting helps your video look nice.\n"
        "Audio makes your video sound clear.\n"
        "This is a very long rambling sentence that keeps going and going without stopping so it easily exceeds twenty words in total length.\n"
        "I just actually wanted to share the the [INSERT STAT] idea.\n"
    )
    result = audit_text(flawed)
    by_id = {r["id"]: r for r in result["rules"]}

    assert result["score"] < 13
    assert result["max_score"] == 13
    assert not by_id[1]["passed"]  # Runway lead-in
    assert 1 in by_id[1]["flagged_lines"]
    assert not by_id[2]["passed"]  # >15-word hook
    assert 1 in by_id[2]["flagged_lines"]
    assert not by_id[4]["passed"]  # Missing Lock-In Zone
    assert not by_id[5]["passed"]  # No named method by line 3
    assert not by_id[6]["passed"]  # 3 consecutive equal-length sentences
    assert not by_id[7]["passed"]  # >20-word sentence
    assert 5 in by_id[7]["flagged_lines"]
    assert not by_id[8]["passed"]  # Filler words "just" / "actually"
    assert 6 in by_id[8]["flagged_lines"]
    assert not by_id[13]["passed"]  # Duplicate word "the the" + [INSERT STAT]
    assert 6 in by_id[13]["flagged_lines"]


def test_audit_clean_script_passes_13_of_13() -> None:
    clean = """# Why Most Shorts Die in 3 Seconds

**Hook:** Most creators lose 70% of viewers before second three.
**Lock-In:** We audited 400 viral shorts and found one simple fix called the Ladder Loop.
It lifts average retention by 3.5x without fancy editing.

**Body 1:** First, cut every greeting.
Viewers swipe the instant they hear a slow intro, so open on the sharpest tension immediately.
Short beats work.
When you pair a crisp four-word punch with a vivid fourteen-word example, attention locks in fast.
Use Dr. Smith's pacing rule: vary every beat so the ear never predicts your cadence.

**Rehook:** But here's the catch that ruins most scripts at the twenty-second mark.

**Body 2:** Your middle drags.
Right when viewers expect a payoff, drop a fresh contrast that flips their first assumption on its head.
That resets curiosity.
Suddenly they stay for the final insight because they need to see how both halves click together.
Keep every sentence under twenty words and read it aloud once.

**CTA:** Comment "LOOP" below and grab our free two-page checklist for your next short.
"""
    result = audit_text(clean)
    failed = [r for r in result["rules"] if not r["passed"]]
    assert failed == [], f"Expected 13/13, failed: {failed}"
    assert result["score"] == 13
    assert 130 <= result["word_count"] <= 260
    assert result["estimated_seconds"] == round(result["word_count"] / 150 * 60)


def test_audit_loads_custom_anti_words_from_rulebook(tmp_path: Path) -> None:
    rulebook = tmp_path / "copywriting_rulebook.md"
    rulebook.write_text(
        "# Copywriting Rulebook\n\n"
        "## Power Words\n"
        "- retention\n\n"
        "## Anti-Words\n"
        "- synergy\n"
        "- leverage (4x)\n\n"
        "## Next Section\n"
        "- ignored\n",
        encoding="utf-8",
    )
    anti_words = load_rulebook_anti_words(rulebook)
    assert anti_words == ["synergy", "leverage"]

    sample = "Stop wasting time on synergy in your hooks.\n"
    result = audit_text(sample, rulebook_anti_words=anti_words)
    rule8 = next(r for r in result["rules"] if r["id"] == 8)
    assert not rule8["passed"]
    assert 1 in rule8["flagged_lines"]
    assert "synergy" in rule8["details"]


def test_parse_view_count_edge_cases() -> None:
    assert parse_view_count("1.234.567") == 1_234_567
    assert parse_view_count(".") == 0
    assert parse_view_count("2,5K") == 2500
    assert parse_view_count("...") == 0


def test_extract_rulebook_zero_breakouts_emits_no_anti_words() -> None:
    channel_data = {
        "source": "youtube",
        "collected_at": "2026-12-01T00:00:00Z",
        "median_views": 5000.0,
        "videos": [
            {
                "id": "u1",
                "title": "Under 1",
                "view_count": 1000,
                "performance_tier": "underperformer",
                "transcript": "Cameras lighting microphones editing workflow tutorial.",
            }
        ],
    }
    md = extract_rulebook(channel_data)
    anti_section = md.split("## Anti-Words", 1)[1]
    assert "\n- " not in anti_section
    assert "Breakouts are required" in anti_section


def test_extract_format_guide_prioritizes_breakouts_over_underperformers() -> None:
    outliers_data = {
        "source": "youtube",
        "collected_at": "2026-12-01T00:00:00Z",
        "median_views": 10000.0,
        "videos": [
            {
                "id": "u1",
                "title": "5 Editing Tricks",
                "channel": "LowA",
                "view_count": 2000,
                "median_ratio": 0.2,
                "performance_tier": "underperformer",
                "transcript": "Number 1 cut silences.",
            },
            {
                "id": "u2",
                "title": "7 Viral Hooks",
                "channel": "LowB",
                "view_count": 3000,
                "median_ratio": 0.3,
                "performance_tier": "underperformer",
                "transcript": "Number 1 curiosity.",
            },
            {
                "id": "u3",
                "title": "3 Lighting Tips",
                "channel": "LowC",
                "view_count": 2500,
                "median_ratio": 0.25,
                "performance_tier": "underperformer",
                "transcript": "Number 1 softbox.",
            },
            {
                "id": "b1",
                "title": "How MrBeast Built a $1B Empire (Case Study)",
                "channel": "Winner",
                "view_count": 80000,
                "median_ratio": 8.0,
                "performance_tier": "breakout",
                "transcript": "We audited his exact revenue teardown.",
            },
        ],
    }
    guide = extract_format_guide(outliers_data)
    assert "Outliers analyzed: `1`" in guide
    assert "## Dominant 90-Day Format: Case Study / Teardown" in guide
    assert "Winner" in guide


