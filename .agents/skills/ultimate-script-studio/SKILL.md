---
name: ultimate-script-studio
description: "Write, optimize, and deterministically audit short-form video scripts (Shorts, Reels, TikTok) using empirical channel rulebooks and a 13-point line linter. Use when asked for short-form scriptwriting, hook optimization, copywriting rulebook extraction, or line-by-line 13-point script audits."
---

# Ultimate Script Studio

Zero-cost, data-grounded workflow for writing and auditing ~50–105 second short-form scripts (130–260 words at 150 WPM; YouTube Shorts, Instagram Reels, TikTok). Do not use this workflow for long-form (>5 minute) essays or written blog posts.

## Prerequisites & Data Paths

- Scripts directory: `.agents/skills/ultimate-script-studio/scripts/`
- Lock-In Zone & Human Substance Gate reference: `.agents/skills/ultimate-script-studio/references/lock_in_paths.md`
- Runtime inputs/outputs: `data/` and `drafts/` (create `drafts/` if missing)
- If `audit_script.py` exits non-zero (`< 13/13`), inspect its flagged line numbers and repair only those lines.

---

## 4-Step Workflow

### Step 1: Check Data & Rulebook

Check whether `data/copywriting_rulebook.md` and `data/format_guide.md` exist.

- **If both exist:** Read both files and extract the winning opener styles, anti-words, rhythm targets, and top 90-day niche format archetype.
- **If either is missing:** Offer two paths before drafting:
  1. **Build empirical rulebook now:**
     - **YouTube:** Run `python3 .agents/skills/ultimate-script-studio/scripts/collect_channel_data.py --my-channel <handle-or-url> --niche-keywords "<keywords>"` followed by `python3 .agents/skills/ultimate-script-studio/scripts/analyze_patterns.py`.
     - **Instagram / TikTok CSV or JSON:** Run `python3 .agents/skills/ultimate-script-studio/scripts/import_social_csv.py <export.csv> --platform auto --mode channel --out data/my_channel_data.json` (and optionally `--mode outliers --out data/niche_90d_outliers.json`), followed by `python3 .agents/skills/ultimate-script-studio/scripts/analyze_patterns.py`.
  2. **Proceed immediately with defaults:** Skip collection and apply the built-in 13-point constraints (130–260 words, hook `<= 15` words, no runway lead-in, Lock-In Zone in lines 2–4, named method by line 3, mid-script rehook, value-ramp CTA).

### Step 2: Generate Research Brief, 6 Hooks & ~250-Word First Draft

Read `.agents/skills/ultimate-script-studio/references/lock_in_paths.md` and combine it with `data/format_guide.md` and `data/copywriting_rulebook.md` (if present).

1. **Concise Topic Brief (3–5 bullets):** Core claim, target viewer tension, concrete proof point, and named mechanism/method.
2. **6 Hook Options (`<= 15` words each, zero runway lead-ins):** Provide one distinct angle per hook (e.g., *This is how*, *Here's how*, *Contrarian*, *Direct Question*, *Numbered/Stat*, *Tease Proof*), each passing Rule 1–3 on its own.
3. **~250-Word First Draft (`drafts/<slug>_v1.md`):** Use the selected hook and winning format structure with explicit spoken-line slots:
   - **Hook** (line 1, `<= 15` words, immediate tension/outcome)
   - **Lock-In Zone** (lines 2–4, using one of the 6 Lock-In formulas + naming the method/framework by line 3)
   - **Body Block 1** (concrete example or first step, varied sentence lengths `<= 20` words/sentence)
   - **Rehook** (mid-script pattern interrupt or escalation)
   - **Body Block 2** (+ optional Body Block 3, crisp takeaway)
   - **Value-Ramp CTA** (earned next step tied directly to the topic, no generic begging)

### Step 3: Run Automated 13-Point Audit & Surgical Remix

Run the deterministic linter against the first draft (omit `--rulebook` if `data/copywriting_rulebook.md` does not exist):

```bash
python3 .agents/skills/ultimate-script-studio/scripts/audit_script.py drafts/<slug>_v1.md --rulebook data/copywriting_rulebook.md
```

1. **Report the baseline:** Display the initial score (for example, `10/13`), word count, estimated spoken runtime, and every flagged rule with its exact line numbers.
2. **Surgical remix loop (max 5 iterations):** Rewrite **only** the flagged lines (preserving clean, passing lines verbatim) and re-run `audit_script.py` until the script scores `13/13` (exit code `0`). If the score is still `< 13/13` after 5 passes, stop iterating and present the remaining flagged lines and suggestions to the user.
3. **Save final draft:** Write the passing `13/13` script to `drafts/<slug>_final.md` and re-verify it with `audit_script.py drafts/<slug>_final.md`.

### Step 4: Present the 3-Gate Completion Summary

Present the `13/13` script from `drafts/<slug>_final.md` alongside the **3-Gate Human Review Checklist**:

1. **Gate 1 — Deterministic Audit (`13/13`):** Confirm zero flagged lines across all 13 rules (word budget, rhythm variance, sentence ceiling, filler/anti-words, hygiene/placeholders).
2. **Gate 2 — Method Named by Line 3:** Confirm the viewer hears a distinct named concept, rule, or mechanism within the first three spoken lines.
3. **Gate 3 — 4-Question Human Substance Gate (Read-Aloud Check):**
   - *Is it genuinely interesting to me?*
   - *Is it as short as it can be?*
   - *Does the hook stand on its own?*
   - *What do I feel when listening back?*
