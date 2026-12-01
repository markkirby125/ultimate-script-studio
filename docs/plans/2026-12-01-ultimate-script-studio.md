# Ultimate Script Studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a self-contained, zero-cost short-form scriptwriting studio, deterministic 13-point script linter, local 3-column browser editor, and Antigravity skill at `/home/paulk/AI_projects/youtube/ultimate-script-studio/`.

**Architecture:** A modular Python 3.10+ CLI toolkit under `.agents/skills/ultimate-script-studio/scripts/` shares a clean JSON schema (`my_channel_data.json`, `niche_90d_outliers.json`) for channel/niche collection (`yt-dlp` or social CSV/JSON), empirical rulebook/format extraction, and deterministic 13-point script auditing. A zero-dependency single-file dark-mode HTML/JS editor (`editor/index.html`) mirrors the exact 13-point audit engine locally in the browser, and `SKILL.md` + `references/lock_in_paths.md` wire the 4-step workflow into Antigravity.

**Tech Stack:** Python 3.10+ (standard library + `yt-dlp` optional runtime CLI, `pytest` for tests), Vanilla HTML5/CSS3/ES6 JS (zero external runtime dependencies for `editor/index.html`).

**Spec:** `/home/paulk/Downloads/gemini-code-1796149305911.md` (reviewed & enhanced below).

---

## Prompt Review & Enhancements Applied

1. **Two-stage `yt-dlp` collection:** `--flat-playlist --dump-json` does not return subtitles or full `upload_date`. `collect_channel_data.py` uses Stage 1 (`--flat-playlist`) to gather IDs/views/median, then Stage 2 (`--skip-download --write-auto-sub --write-sub --sub-lang en --sub-format vtt`) into a temp dir with VTT deduplication.
2. **Classification boundary fix:** Videos `>= 3.0x` median → `"breakout"`, `< 1.0x` → `"underperformer"`, and `1.0x <= ratio < 3.0x` → `"baseline"` (preventing unclassified gaps and `median == 0` division errors).
3. **Resilient niche outlier baseline:** Caches per-channel median lookups and falls back to `batch_median` if a host channel lookup fails, recording `baseline_source`.
4. **Flexible CSV/JSON social import:** Handles UTF-8 BOM (`utf-8-sig`), case-insensitive Meta Business Suite & TikTok Studio column aliases, shorthand view counts (`"1.2K"`, `"3.4M"`, `"12,345"`), and caption-to-transcript fallback.
5. **Markdown-aware sentence & line tracking in `audit_script.py`:** Strips `# Headings` and optional slot prefixes (`**Hook:**`, `Body 1:`) when auditing spoken prose while preserving 1-indexed file line numbers and running Rule 13 bracket-placeholder detection on raw text. Respects decimals (`3.5x`) and abbreviations (`Dr.`, `e.g.`) during sentence splitting.
6. **Rulebook-to-linter integration:** `--rulebook data/copywriting_rulebook.md` dynamically merges extracted anti-words into Rule 8.

## Global Constraints

- Project root: `/home/paulk/AI_projects/youtube/ultimate-script-studio/`
- Skill directory: `.agents/skills/ultimate-script-studio/` (with symlink/copy instructions printed for `~/.gemini/config/skills/ultimate-script-studio/` and `~/.agents/skills/ultimate-script-studio/`).
- Zero paid APIs, zero Sandcastles MCP, zero external JS/CSS CDN dependencies in `editor/index.html`.
- Python standard library for all core logic (`json`, `csv`, `re`, `statistics`, `argparse`, `subprocess`, `tempfile`, `pathlib`); `yt-dlp` only invoked as a subprocess during live collection.
- All 13 audit rules must be deterministic, unit-tested, and kept in parity between `audit_script.py` and `editor/index.html`.

## Review Focus

1. **Empty/zero-view or single-video channel data:** Median is `0` or there are 0 breakouts/underperformers — `collect_channel_data.py` and `analyze_patterns.py` must not crash with `ZeroDivisionError` or `StatisticsError`; they must classify safely and emit a clear notice in `copywriting_rulebook.md`.
2. **Rolling YouTube VTT auto-captions:** VTT files repeat lines across cue blocks with `<00:00:01.200><c>` tags — `parse_vtt()` must strip timestamps/tags and deduplicate consecutive repeated lines without mangling punctuation.
3. **Social CSV edge cases:** UTF-8 BOM, comma/suffix numbers (`"14,200"`, `"2.5K"`, `"1.1M"`), missing transcript column — `import_social_csv.py` must normalize cleanly and fall back to caption/description.
4. **Markdown & abbreviations in `audit_script.py`:** Headings (`# Draft`), slot labels (`**Hook:**`), decimals (`3.5x`), and `[INSERT PROOF]` placeholders — must not inflate word count or split `3.5x` into two sentences, while still flagging `[INSERT PROOF]` under Rule 13.
5. **Rulebook custom anti-words:** When `--rulebook` is passed to `audit_script.py`, custom anti-words listed in the rulebook must be flagged by Rule 8 alongside the built-in filler list.

## Subagent & Model Tier Allocation

| Task | Deliverable | Recommended Model & Effort | `invoke_subagent` `Model` | Skills to Apply |
| :--- | :--- | :--- | :--- | :--- |
| Task 1 | Project scaffold, `requirements.txt`, `references/lock_in_paths.md` | **Hydrogen Lite (Low)** | `flash_lite` | — |
| Task 2 | `collect_channel_data.py` + `import_social_csv.py` + tests | **Neon (Medium)** | `inherit` | `tdd` |
| Task 3 | `analyze_patterns.py` + tests | **Neon (Medium)** | `inherit` | `tdd` |
| Task 4 | `audit_script.py` (13-point deterministic linter) + tests | **Neon (High)** | `inherit` | `tdd` |
| Task 5 | `editor/index.html` (3-column browser UI + JS 13-point linter) | **Neon (High)** | `inherit` | — |
| Task 6 | `SKILL.md`, `README.md`, skill validation & full test run | **Hydrogen (Medium)** | `flash` | `skill-writer`, `skill-check`, `lint-and-validate` |

*(Zero Carbon tasks needed — Neon handles all core logic and UI cleanly while Hydrogen / Hydrogen Lite handle docs and scaffolding.)*

---

## File Structure

```text
/home/paulk/AI_projects/youtube/ultimate-script-studio/
├── .agents/
│   └── skills/
│       └── ultimate-script-studio/
│           ├── SKILL.md
│           ├── references/
│           │   └── lock_in_paths.md
│           └── scripts/
│               ├── collect_channel_data.py
│               ├── import_social_csv.py
│               ├── analyze_patterns.py
│               └── audit_script.py
├── editor/
│   └── index.html
├── tests/
│   └── test_studio.py
├── data/                # Created at runtime (gitignored except .gitkeep)
├── drafts/              # Created at runtime (gitignored except .gitkeep)
├── docs/
│   └── plans/
│       └── 2026-12-01-ultimate-script-studio.md
├── requirements.txt
└── README.md
```

---

### Task 1: Project Scaffold & Lock-In Zone Reference

**Subagent:** `Model: "flash_lite"` (Hydrogen Lite, Low effort)

**Files:**
- Create: `requirements.txt`
- Create: `.agents/skills/ultimate-script-studio/references/lock_in_paths.md`
- Create: `data/.gitkeep`, `drafts/.gitkeep`

**Interfaces:**
- Produces: Directory layout, `requirements.txt` (`yt-dlp`, `pytest`), and `references/lock_in_paths.md` documenting the 6 Lock-In Zone formulas (*1. Tease Proof*, *2. Tease Transformation*, *3. Clarifying Contrast*, *4. Magic Box Named Concept*, *5. Proactive Objection Handling*, *6. Double Down*) + the 4-question Human Substance Gate.

- [ ] **Step 1: Create `requirements.txt` and `.gitkeep` files**

```text
yt-dlp>=2024.8.6
pytest>=8.0.0
```

- [ ] **Step 2: Create `.agents/skills/ultimate-script-studio/references/lock_in_paths.md`**

Include for each of the 6 Lock-In paths:
- Name, purpose, trigger signals/keywords, 2 concrete short-form examples, and when to use it.
- Full 4-question Human Substance Gate section:
  1. Is it genuinely interesting to me?
  2. Is it as short as it can be?
  3. Does the hook stand on its own?
  4. What do I feel when listening back?

- [ ] **Step 3: Verify files exist**

```bash
ls -la requirements.txt .agents/skills/ultimate-script-studio/references/lock_in_paths.md
```

---

### Task 2: Local Data Collector & Social CSV/JSON Importer

**Subagent:** `Model: "inherit"` (Neon, Medium effort) · **Skill:** `tdd`

**Files:**
- Create: `.agents/skills/ultimate-script-studio/scripts/collect_channel_data.py`
- Create: `.agents/skills/ultimate-script-studio/scripts/import_social_csv.py`
- Create: `tests/test_studio.py` (collector & importer test section)

**Interfaces:**
- Produces (shared JSON schema for `data/my_channel_data.json` and `data/niche_90d_outliers.json`):
  ```json
  {
    "source": "youtube|instagram|tiktok",
    "collected_at": "ISO-8601",
    "median_views": 12500.0,
    "videos": [
      {
        "id": "str",
        "title": "str",
        "url": "str",
        "channel": "str",
        "view_count": 45000,
        "duration": 58,
        "upload_date": "20261115",
        "transcript": "str",
        "transcript_source": "vtt|caption|title",
        "median_ratio": 3.6,
        "performance_tier": "breakout|baseline|underperformer",
        "baseline_source": "channel_median|batch_median"
      }
    ]
  }
  ```
- Pure functions exported for testing:
  - `collect_channel_data.parse_vtt(vtt_text: str) -> str`
  - `collect_channel_data.classify_videos(videos: list[dict], breakout_mult: float = 3.0) -> tuple[float, list[dict]]`
  - `import_social_csv.parse_view_count(raw: str | int | float) -> int`
  - `import_social_csv.import_social_file(input_path: Path, platform: str = "auto") -> dict`

- [ ] **Step 1: Write failing tests in `tests/test_studio.py`**
  - `test_parse_vtt_strips_timestamps_tags_and_duplicates`: verifies rolling VTT cues collapse cleanly.
  - `test_classify_videos_breakout_baseline_underperformer`: verifies `>=3.0x` → `breakout`, `1.0x..2.99x` → `baseline`, `<1.0x` → `underperformer`.
  - `test_classify_videos_zero_median_safe`: verifies all-zero views doesn't raise `ZeroDivisionError`.
  - `test_import_social_csv_instagram_and_tiktok`: verifies BOM handling, `"12,400"` / `"2.5K"` / `"1.1M"` view parsing, caption-to-transcript fallback, and schema parity.

- [ ] **Step 2: Run pytest to verify tests fail**
  - Run: `pytest tests/test_studio.py -v`

- [ ] **Step 3: Implement `collect_channel_data.py` and `import_social_csv.py`**
  - `collect_channel_data.py`: CLI flags `--my-channel`, `--niche-keywords`, `--limit` (default 30), `--days` (default 90), `--out-dir` (default `data`). Implements 2-stage `yt-dlp` fetch, VTT parser, median/ratio classifier, and host-channel median cache with `batch_median` fallback.
  - `import_social_csv.py`: CLI flags `input_file`, `--platform auto|instagram|tiktok`, `--mode channel|outliers`, `--out` (default `data/my_channel_data.json`).

- [ ] **Step 4: Run pytest to verify all Task 2 tests pass**
  - Run: `pytest tests/test_studio.py -v`

---

### Task 3: Copywriting Rulebook & Format Guide Generator

**Subagent:** `Model: "inherit"` (Neon, Medium effort) · **Skill:** `tdd`

**Files:**
- Create: `.agents/skills/ultimate-script-studio/scripts/analyze_patterns.py`
- Modify: `tests/test_studio.py` (append pattern analysis tests)

**Interfaces:**
- Consumes: `data/my_channel_data.json` and `data/niche_90d_outliers.json` (schema from Task 2).
- Produces:
  - `data/copywriting_rulebook.md` (with machine-parseable `## Anti-Words` bullet list for `audit_script.py`).
  - `data/format_guide.md` (ranked 90-day niche archetypes + top-performing reference template).
  - Pure functions:
    - `analyze_patterns.extract_rulebook(channel_data: dict) -> str`
    - `analyze_patterns.extract_format_guide(outliers_data: dict) -> str`
    - `analyze_patterns.classify_archetype(title: str, transcript: str) -> str`

- [ ] **Step 1: Write failing tests in `tests/test_studio.py`**
  - `test_extract_rulebook_compares_breakouts_vs_underperformers`: verifies opener win-rates, time-to-named-mechanism percentage, short/medium/long rhythm ratios, and power-words vs anti-words sections.
  - `test_extract_rulebook_handles_empty_breakouts`: verifies graceful fallback notice without crashing.
  - `test_extract_format_guide_ranks_archetypes`: verifies `Breakdown`, `Listicle`, `Sequential Tutorial`, `Case Study / Teardown`, `Myth vs. Reality` classification and top template selection.

- [ ] **Step 2: Run pytest to verify new tests fail**
  - Run: `pytest tests/test_studio.py -k "rulebook or format_guide" -v`

- [ ] **Step 3: Implement `analyze_patterns.py`**
  - CLI flags: `--channel-data data/my_channel_data.json`, `--outliers-data data/niche_90d_outliers.json`, `--out-dir data`.

- [ ] **Step 4: Run pytest to verify all Task 3 tests pass**
  - Run: `pytest tests/test_studio.py -v`

---

### Task 4: Deterministic 13-Point Line Audit System (`audit_script.py`)

**Subagent:** `Model: "inherit"` (Neon, High effort) · **Skill:** `tdd`

**Files:**
- Create: `.agents/skills/ultimate-script-studio/scripts/audit_script.py`
- Modify: `tests/test_studio.py` (append 13-point audit tests)

**Interfaces:**
- Consumes: Any `.md`/`.txt` script file + optional `--rulebook data/copywriting_rulebook.md`.
- Produces:
  - Pure function: `audit_script.audit_text(text: str, rulebook_anti_words: list[str] | None = None, min_words: int = 130, max_words: int = 260) -> dict`
  - Return dict shape:
    ```python
    {
      "score": int,          # 0..13
      "max_score": 13,
      "word_count": int,
      "estimated_seconds": int,
      "rules": [
        {
          "id": int,         # 1..13
          "name": str,
          "passed": bool,
          "flagged_lines": list[int],
          "details": str,
          "suggestion": str
        }
      ]
    }
    ```
  - CLI: `python3 audit_script.py <script.md> [--rulebook data/copywriting_rulebook.md] [--json] [--min-words 130] [--max-words 260]` (exit code `0` on `13/13`, `1` otherwise unless `--no-fail`).

- [ ] **Step 1: Write failing tests in `tests/test_studio.py`**
  - `test_audit_flawed_script_flags_exact_defects`: tests a deliberately flawed draft with runway hook (`"Hey guys, today we're going to..."`), >15-word hook, missing Lock-In Zone, no named method by line 3, 3 consecutive equal-length sentences, a 23-word sentence, filler words (`"just"`, `"actually"`), missing rehook, duplicate word (`"the the"`), and `[INSERT STAT]` placeholder — asserts each corresponding rule fails with exact line numbers.
  - `test_audit_clean_script_passes_13_of_13`: verifies a well-structured ~180-word script with Markdown headings (`# Title`) and decimals (`3.5x`) passes `13/13`.
  - `test_audit_loads_custom_anti_words_from_rulebook`: verifies `--rulebook` anti-words trigger Rule 8.

- [ ] **Step 2: Run pytest to verify new tests fail**
  - Run: `pytest tests/test_studio.py -k "audit" -v`

- [ ] **Step 3: Implement `audit_script.py`**
  - Implement all 13 rules with exact line-number tracking, Markdown heading/slot-label stripping, abbreviation/decimal-safe sentence splitting, and rulebook anti-word loader.

- [ ] **Step 4: Run pytest to verify all Task 4 tests pass**
  - Run: `pytest tests/test_studio.py -v`

---

### Task 5: Interactive 3-Column Browser Script Editor (`editor/index.html`)

**Subagent:** `Model: "inherit"` (Neon, High effort)

**Files:**
- Create: `editor/index.html`

**Interfaces:**
- Consumes: User drafts (`.md`/`.json`), optional `copywriting_rulebook.md` loaded via file picker (with built-in defaults).
- Produces: Single-file zero-dependency dark-mode web app with:
  - **Left Sidebar (Script Blueprint):** Clickable slots (`Hook`, `Lock-In Zone` + 6-path dropdown with starter templates, `Body Block 1`, `Rehook`, `Body Block 2`, `Optional Body Block 3`, `Value-Ramp CTA`) with live pass/fail badges.
  - **Center Workspace:** Live editor + inline failing-line highlights, live `X/13` score, word count, spoken runtime (`MM:SS` at 150 WPM), Load/Save `.md` and `.json`, plus "Load Sample Script" button for instant demo.
  - **Right Sidebar:** Rulebook viewer (loadable `copywriting_rulebook.md`) + interactive 4-question Human Substance Gate checklist.
  - **JS Audit Engine:** Exact parity port of all 13 rules from `audit_script.py`.

- [ ] **Step 1: Build `editor/index.html`**
  - Clean CSS custom properties, dark mode, 3-column responsive CSS grid, vanilla ES6 JS, zero external links/CDNs.

- [ ] **Step 2: Verify JS syntax and rule parity**
  - Extract inline `<script>` and run `node --check` to guarantee zero syntax errors, plus verify all 13 rule IDs are present.

---

### Task 6: Antigravity Skill (`SKILL.md`), `README.md` & Final Verification

**Subagent:** `Model: "flash"` (Hydrogen, Medium effort) · **Skills:** `skill-writer`, `skill-check`, `lint-and-validate`

**Files:**
- Create: `.agents/skills/ultimate-script-studio/SKILL.md`
- Create: `README.md`

**Interfaces:**
- `SKILL.md`: Valid YAML frontmatter (`name: ultimate-script-studio`, trigger-optimized `description`) + exact 4-step workflow:
  1. Check Data & Rulebook (offer `collect_channel_data.py` + `analyze_patterns.py` or default rules).
  2. Generate Research Brief, 6 Hooks & ~250-Word First Draft (`drafts/<slug>_v1.md`).
  3. Run `audit_script.py` & Surgical Remix loop until `13/13` (`drafts/<slug>_final.md`).
  4. Present 3-Gate Completion Summary (zero flagged lines, method named by line 3, 4 read-aloud substance questions).
- `README.md`: Exact commands to install dependencies, generate rulebook (YouTube or CSV), launch `editor/index.html`, run `audit_script.py`, run `pytest`, and symlink/copy the skill to `~/.gemini/config/skills/ultimate-script-studio/`.

- [ ] **Step 1: Write `.agents/skills/ultimate-script-studio/SKILL.md` and `README.md`**
- [ ] **Step 2: Run full test suite (`pytest tests/test_studio.py -v`) and CLI smoke test on a sample script**
- [ ] **Step 3: Print exact global symlink/copy command for `~/.gemini/config/skills/ultimate-script-studio/`**
