# Ultimate Script Studio

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://docs.python.org/3/library/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests: 15 Passing](https://img.shields.io/badge/tests-15%20passing-brightgreen.svg)](tests/test_studio.py)
[![Zero API Keys](https://img.shields.io/badge/API%20Keys-None%20Required-orange.svg)](#faq)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20Code-purple.svg)](.agents/skills/ultimate-script-studio/SKILL.md)

**Ultimate Script Studio** is a free, zero-API-key, local-first short-form video scriptwriting toolkit, deterministic **13-point script linter**, **3-column dark-mode browser editor**, and **AI Agent Skill** for **YouTube Shorts, Instagram Reels, and TikTok**.

> **TL;DR (for developers & AI agents):** Collect short-form channel performance and transcripts via [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) or Meta Business Suite / TikTok Studio CSV/JSON exports → extract an empirical `copywriting_rulebook.md` and `format_guide.md` comparing `>= 3.0x` median breakouts vs. `< 1.0x` underperformers → audit and surgically remix drafts until they score **13/13** in Python CLI or the zero-dependency browser editor (`editor/index.html`).

---

## Quick Facts

| Capability | Details |
| :--- | :--- |
| **Target Formats** | YouTube Shorts, Instagram Reels, TikTok (`130–260 words`, ~52–104s at 150 WPM) |
| **External APIs / Cost** | **$0** — No YouTube Data API key, no Sandcastles MCP, no paid SaaS connectors |
| **Core Runtime** | [Python 3.10+ Standard Library](https://docs.python.org/3/library/) + [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) (optional live crawl) |
| **Browser Editor** | Single-file zero-dependency HTML5/CSS3/ES6 JS (`editor/index.html`, works offline via `file://`) |
| **Agent Skill Standard** | Compatible with [Agent Skills](https://agentskills.io/) (Antigravity CLI, Claude Code, Gemini CLI) |
| **Test Suite** | [`pytest`](https://docs.pytest.org/) (`tests/test_studio.py` — 15 unit & regression tests) |

---

## Architecture & Directory Layout

```text
ultimate-script-studio/
├── .agents/skills/ultimate-script-studio/
│   ├── SKILL.md                         # 4-step Agent Skill workflow (Antigravity / Claude Code)
│   ├── references/
│   │   └── lock_in_paths.md             # 6 Lock-In Zone formulas + 4-Question Human Substance Gate
│   └── scripts/
│       ├── collect_channel_data.py      # 2-stage yt-dlp collector + WebVTT deduplicator
│       ├── import_social_csv.py         # Instagram (Meta Business Suite) & TikTok CSV/JSON importer
│       ├── analyze_patterns.py          # Breakout vs. underperformer rulebook & format guide generator
│       └── audit_script.py              # Deterministic 13-point line-by-line script linter
├── editor/
│   └── index.html                       # Zero-dependency 3-column dark-mode browser script editor
├── docs/
│   ├── DATA_SCHEMA.md                   # JSON schema, CSV column aliases, and 13-rule reference
│   └── plans/                           # Architecture & implementation plan
├── tests/
│   └── test_studio.py                   # Pytest suite (collector, importer, analyzer, 13-point linter)
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 1. Install Dependencies

Python 3.10+ is required. Install [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) (for live YouTube collection) and [`pytest`](https://docs.pytest.org/) (for tests):

```bash
pip install -r requirements.txt
```

---

## 2. Generate Your Rulebook & Format Guide

### Option A: YouTube Shorts / Videos (`yt-dlp` — No API Key)

Collect your channel's recent Shorts (`--tab shorts`, default) or long-form uploads (`--tab videos`) plus 90-day niche outliers, then extract `data/copywriting_rulebook.md` and `data/format_guide.md`:

```bash
python3 .agents/skills/ultimate-script-studio/scripts/collect_channel_data.py \
  --my-channel @yourhandle \
  --tab shorts \
  --niche-keywords "your niche,second topic" \
  --limit 30 --days 90 --max-duration 180 --out-dir data

python3 .agents/skills/ultimate-script-studio/scripts/analyze_patterns.py \
  --channel-data data/my_channel_data.json \
  --outliers-data data/niche_90d_outliers.json \
  --out-dir data
```

- Uses a 2-stage `yt-dlp` pipeline (Stage 1 flat metadata + median calculation; Stage 2 [WebVTT](https://www.w3.org/TR/webvtt1/) subtitle extraction with rolling-caption deduplication).
- Classifies videos as `breakout` (`>= 3.0x` median), `baseline` (`1.0x–2.99x`), or `underperformer` (`< 1.0x`).

### Option B: Instagram Reels / TikTok Studio CSV or JSON Export

Import native Meta Business Suite or TikTok Studio analytics exports into the exact same JSON schema (see [docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md) for all supported column aliases and shorthand view formats like `12,345`, `2.5K`, `1.1M`):

```bash
# Channel history -> data/my_channel_data.json
python3 .agents/skills/ultimate-script-studio/scripts/import_social_csv.py \
  path/to/channel_export.csv --platform auto --mode channel

# Optional: 90-day niche outliers -> data/niche_90d_outliers.json
python3 .agents/skills/ultimate-script-studio/scripts/import_social_csv.py \
  path/to/outliers_export.csv --platform auto --mode outliers

python3 .agents/skills/ultimate-script-studio/scripts/analyze_patterns.py --out-dir data
```

---

## 3. Audit Any Script (Deterministic 13-Point Linter)

Run the linter against any `.md` or `.txt` script (exits `0` on `13/13`, `1` otherwise):

```bash
python3 .agents/skills/ultimate-script-studio/scripts/audit_script.py \
  drafts/my_script_v1.md \
  --rulebook data/copywriting_rulebook.md
```

Useful flags: `--json`, `--min-words 130`, `--max-words 260`, `--no-fail`.

### The 13 Deterministic Audit Rules

| # | Rule | What It Enforces |
| :-: | :--- | :--- |
| 1 | **No Runway Lead-In** | Flags Line 1 for slow intros (`"hey guys"`, `"in this video"`, `"today we're going to"`, `"welcome back"`) |
| 2 | **Tight Hook Length** | Line 1 must be `<= 15` words |
| 3 | **Hook Outcome / Tension** | Line 1 states a concrete topic + implied payoff or tension |
| 4 | **Lock-In Zone (Lines 2–4)** | Sentences 2–4 match one of the [6 Lock-In Zone formulas](.agents/skills/ultimate-script-studio/references/lock_in_paths.md) |
| 5 | **Named Method by Line 3** | Proprietary framework, rule, method, or quoted concept named within first 3 sentences |
| 6 | **Sentence Rhythm Variance** | No 3 consecutive sentences all within `±3` words of each other |
| 7 | **Single-Sentence Ceiling** | No single sentence longer than `20` words |
| 8 | **Filler & Hedge Words** | Flags `"just"`, `"actually"`, `"really"`, `"basically"`, `"literally"`, `"kind of"`, `"sort of"` + custom `--rulebook` anti-words |
| 9 | **Multi-Block Body** | At least 2 distinct body blocks delivering separate insights |
| 10 | **Mid-Script Rehook** | Curiosity-reset transition between `45–95` words (~20–25s mark) |
| 11 | **Aligned Value-Ramp CTA** | Final lines offer a topic-aligned "net give" next step |
| 12 | **Short-Form Word Budget** | Total spoken words inside `130–260` (configurable) |
| 13 | **Read-Aloud Hygiene** | Flags duplicate consecutive words (`"the the"`), missing terminal punctuation, or `[PLACEHOLDER]` brackets |

---

## 4. Launch the 3-Column Browser Script Editor

`editor/index.html` is a zero-dependency, single-file dark-mode studio with **100% parity** with `audit_script.py`:

- **Left Sidebar (Script Blueprint):** Clickable slots (`Hook`, `Lock-In Zone` with 6-path dropdown + starter templates, `Body Block 1`, `Rehook`, `Body Block 2`, `Optional Body Block 3`, `Value-Ramp CTA`) with live pass/fail badges.
- **Center Workspace:** Real-time inline linter, `X/13` score, word count, `MM:SS` spoken runtime at 150 WPM, `.md`/`.json` import/export, and built-in sample/flawed demo scripts.
- **Right Sidebar:** Loadable `copywriting_rulebook.md` viewer (live-parses `## Anti-Words` into Rule 8) + interactive **4-Question Human Substance Gate**.

Open `editor/index.html` directly in any browser or serve locally:

```bash
python3 -m http.server 8000 --directory editor
# Open http://localhost:8000
```

---

## 5. Run the Test Suite

```bash
pytest tests/test_studio.py -v
```

---

## 6. Install as a Global AI Agent Skill

Run from the root of this repository to install `/ultimate-script-studio` globally for **Antigravity**, **Gemini CLI**, and **Claude Code**:

### Symlink (Recommended — stays synced with this repo)

```bash
mkdir -p ~/.gemini/config/skills ~/.agents/skills ~/.claude/skills
ln -sfn "$(pwd)/.agents/skills/ultimate-script-studio" ~/.gemini/config/skills/ultimate-script-studio
ln -sfn "$(pwd)/.agents/skills/ultimate-script-studio" ~/.agents/skills/ultimate-script-studio
ln -sfn "$(pwd)/.agents/skills/ultimate-script-studio" ~/.claude/skills/ultimate-script-studio
```

### Copy (Standalone Snapshot)

```bash
mkdir -p ~/.gemini/config/skills/ultimate-script-studio ~/.agents/skills/ultimate-script-studio ~/.claude/skills/ultimate-script-studio
cp -r "$(pwd)/.agents/skills/ultimate-script-studio/." ~/.gemini/config/skills/ultimate-script-studio/
cp -r "$(pwd)/.agents/skills/ultimate-script-studio/." ~/.agents/skills/ultimate-script-studio/
cp -r "$(pwd)/.agents/skills/ultimate-script-studio/." ~/.claude/skills/ultimate-script-studio/
```

---

## FAQ

**Do I need a YouTube Data API key?**
No. `collect_channel_data.py` runs unauthenticated [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) locally with zero API keys, zero OAuth, and zero Google account ban risk. For Instagram/TikTok or offline workflows, use `import_social_csv.py`.

**Does the browser editor require Node.js or a build step?**
No. `editor/index.html` is a single self-contained HTML file with zero external CDN dependencies.

**Where is the JSON/CSV schema documented?**
See [docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md) and [references/lock_in_paths.md](.agents/skills/ultimate-script-studio/references/lock_in_paths.md).

---

## Related Kirby Projects

Built by **[Paul Kirby (@markkirby125)](https://github.com/markkirby125)**. Explore related open-source video, writing, and AI agent projects:

- **[kirby-viral-shorts-formula](https://github.com/markkirby125/kirby-viral-shorts-formula)** — Viral short-form video structure & retention framework
- **[kirby-local-first-video-pipeline](https://github.com/markkirby125/kirby-local-first-video-pipeline)** — 100% local narration-led video production stack (MOSS audio + coded `ffmpeg`/PIL assembly)
- **[kirby-great-essay](https://github.com/markkirby125/kirby-great-essay)** — Editorial framework for authoritative, high-retention long-form writing
- **[kirby-skills-collection](https://github.com/markkirby125/kirby-skills-collection)** — Centralized directory of Kirby AI agent skills and SOPs
- **[kirby-help](https://github.com/markkirby125/kirby-help)** — Interactive reference directory for installed Kirby skills
- **[kirby-governor-mcp](https://github.com/markkirby125/kirby-governor-mcp)** — Zero-trust Autonomous Engineering Governor MCP server
- **[kirby-agentic-marketing-fleet](https://github.com/markkirby125/kirby-agentic-marketing-fleet)** — Autonomous multi-agent AI marketing fleet for Claude Code, Gemini CLI, and Antigravity

---

## License

Released under the [MIT License](LICENSE).
