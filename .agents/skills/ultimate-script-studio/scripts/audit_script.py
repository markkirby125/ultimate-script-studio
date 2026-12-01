#!/usr/bin/env python3
"""13-Rule Deterministic Short-Form Script Auditor for Ultimate Script Studio."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_FILLERS: tuple[str, ...] = (
    "just",
    "actually",
    "really",
    "basically",
    "literally",
    "kind of",
    "sort of",
)

RUNWAY_PATTERNS: tuple[str, ...] = (
    r"\bin this video\b",
    r"\btoday we(?:['’]re| are) going to\b",
    r"\blet['’]?s talk about\b",
    r"\bhey guys\b",
    r"\bwelcome back\b",
    r"\bin today['’]?s video\b",
    r"\bwhat['’]?s up guys\b",
)

HOOK_TENSION_RE = re.compile(
    r"(?:\d|%|\$|\?|"
    r"\b(?:stop|never|why|how|double|triple|cut|fix|kill|steal|build|grow|save|"
    r"lose|mistake|mistakes|secret|truth|wrong|fast|without|instead|before|after|"
    r"more|less|best|worst|fail|failed|failing|ruin|ruining|cost|costing|beats|"
    r"works|working|break|broken|hidden|exact|only|every|nobody|most)\b)",
    re.IGNORECASE,
)

LOCKIN_RE = re.compile(
    r"(?:\d|%|\$|"
    r"\b(?:tested|audited|analyzed|data|proof|results|views|clients|million|thousand|"
    r"before|after|turn|from|into|double|triple|faster|easier|without|"
    r"not|instead|most people|everyone|unlike|wrong|but|however|never|stop|"
    r"framework|rule|method|system|loop|effect|formula|protocol|principle|technique|"
    r"even if|no matter|don'?t need|sounds|worry|"
    r"means|because|every|exact|simple|single|here'?s|that'?s why)\b|"
    r"[\"“][^\"”]{2,40}[\"”])",
    re.IGNORECASE,
)

NAMED_METHOD_RE = re.compile(
    r"(?:\b(?:framework|rule|method|system|loop|effect|formula|protocol|principle|"
    r"technique|law|matrix|ladder|engine|blueprint|stack|ratio|cycle|model)\b|"
    r"[\"“][^\"”]{2,40}[\"”])",
    re.IGNORECASE,
)

REHOOK_RE = re.compile(
    r"(?:\?|"
    r"\b(?:but here'?s the catch|here'?s the catch|wait|here'?s why|the twist|"
    r"plot twist|now|however|except|what most people miss|here'?s the problem|"
    r"here'?s the thing|the catch|here'?s where|but most|yet most)\b)",
    re.IGNORECASE,
)

CTA_RE = re.compile(
    r"\b(?:comment|grab|download|try|save|link|guide|template|next|free|"
    r"checklist|watch|bookmark|steal|copy|dm|click|check out)\b",
    re.IGNORECASE,
)

SLOT_PREFIX_RE = re.compile(
    r"^\s*(?:"
    r"\*\*[^*]{1,30}:\*\*\s*|"
    r"__[^_]{1,30}:__\s*|"
    r"(?:Hook|Lock[- ]?In(?:\s+Zone)?|Body(?:\s+Block)?\s*\d*|Re-?hook|"
    r"Bridge|Transition|CTA|Call\s+to\s+Action|Outro|Intro|Payoff|Line\s*\d+)\s*:\s*"
    r")",
    re.IGNORECASE,
)

HEADING_OR_HR_RE = re.compile(r"^\s*(?:#{1,6}\s+|[-*_]{3,}\s*$)")
ABBREV_RE = re.compile(
    r"\b(?:Dr|Mr|Mrs|Ms|Prof|Sr|Jr|vs|etc|e\.g|i\.e|U\.S|U\.K)\.",
    re.IGNORECASE,
)
DECIMAL_RE = re.compile(r"(?<=\d)\.(?=\d)")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’.-][A-Za-z0-9]+)*")
DUP_WORD_RE = re.compile(r"\b([A-Za-z]+)\s+\1\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\[[A-Za-z0-9_\s\-/]{2,}\]")
TERMINAL_PUNCT_RE = re.compile(r"""[.!?…]["'”’)\]]*$""")


@dataclass
class Sentence:
    text: str
    line: int
    word_count: int
    block_idx: int
    start_word_idx: int


def load_rulebook_anti_words(rulebook_path: Path) -> list[str]:
    """Parse `- word` bullets under `## Anti-Words` in a copywriting rulebook."""
    if not rulebook_path.exists():
        return []
    words: list[str] = []
    in_section = False
    for raw in rulebook_path.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if stripped.startswith("## "):
            in_section = stripped.lower() == "## anti-words"
            continue
        if not in_section:
            continue
        if stripped.startswith("- "):
            item = stripped[2:].strip()
            item = re.sub(r"\s*\([^)]*\)\s*$", "", item).strip()
            item = item.strip("`*_\"'").lower()
            if item and not item.startswith("("):
                words.append(item)
    return words


def _count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def _strip_inline_md(text: str) -> str:
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text.strip()


def _split_sentences_on_line(line: str) -> list[str]:
    protected = DECIMAL_RE.sub("\x00", line)
    protected = ABBREV_RE.sub(lambda m: m.group(0).replace(".", "\x00"), protected)
    parts = re.split(r"(?:(?<=[.!?])|(?<=[.!?][\"'”’]))\s+", protected.strip())
    return [p.replace("\x00", ".").strip() for p in parts if p.strip()]


def _extract_sentences(text: str) -> tuple[list[Sentence], list[tuple[int, str]]]:
    """Extract spoken sentences and cleaned spoken lines with 1-indexed line numbers."""
    sentences: list[Sentence] = []
    spoken_lines: list[tuple[int, str]] = []
    block_idx = 0
    in_block = False
    word_cursor = 0

    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or HEADING_OR_HR_RE.match(stripped):
            if in_block:
                block_idx += 1
                in_block = False
            continue

        cleaned = SLOT_PREFIX_RE.sub("", stripped)
        cleaned = _strip_inline_md(cleaned)
        if not cleaned:
            continue

        in_block = True
        spoken_lines.append((lineno, cleaned))
        for sent_text in _split_sentences_on_line(cleaned):
            wc = _count_words(sent_text)
            if wc == 0:
                continue
            sentences.append(
                Sentence(
                    text=sent_text,
                    line=lineno,
                    word_count=wc,
                    block_idx=block_idx,
                    start_word_idx=word_cursor,
                )
            )
            word_cursor += wc

    return sentences, spoken_lines


def audit_text(
    text: str,
    rulebook_anti_words: list[str] | None = None,
    min_words: int = 130,
    max_words: int = 260,
) -> dict:
    """Audit a short-form script against the 13 deterministic rules."""
    sentences, spoken_lines = _extract_sentences(text)
    total_words = sum(s.word_count for s in sentences)
    estimated_seconds = round(total_words / 150 * 60)

    rules: list[dict] = []

    def add_rule(
        rule_id: int,
        name: str,
        passed: bool,
        flagged_lines: list[int],
        details: str,
        suggestion: str,
    ) -> None:
        rules.append(
            {
                "id": rule_id,
                "name": name,
                "passed": passed,
                "flagged_lines": sorted(set(flagged_lines)),
                "details": details,
                "suggestion": "" if passed else suggestion,
            }
        )

    s1 = sentences[0] if sentences else None

    # 1. No Runway Lead-In
    if s1 is None:
        add_rule(1, "No Runway Lead-In", False, [], "No spoken sentences found.", "Start directly with a sharp hook.")
    else:
        matched_runway = [p for p in RUNWAY_PATTERNS if re.search(p, s1.text, re.IGNORECASE)]
        add_rule(
            1,
            "No Runway Lead-In",
            not matched_runway,
            [s1.line] if matched_runway else [],
            "Clean cold open." if not matched_runway else f"Runway lead-in detected on line {s1.line}.",
            "Cut the greeting/throat-clearing and start directly with the core claim or tension.",
        )

    # 2. Tight Hook Length
    if s1 is None:
        add_rule(2, "Tight Hook Length", False, [], "No hook sentence found.", "Write a hook of 15 words or fewer.")
    else:
        ok = s1.word_count <= 15
        add_rule(
            2,
            "Tight Hook Length",
            ok,
            [] if ok else [s1.line],
            f"Hook is {s1.word_count} words (limit: 15).",
            "Trim the opening sentence to 15 words or fewer.",
        )

    # 3. Hook Outcome/Tension Clarity
    if s1 is None:
        add_rule(3, "Hook Outcome/Tension Clarity", False, [], "No hook sentence found.", "State a concrete topic and payoff or tension in line 1.")
    else:
        ok = bool(HOOK_TENSION_RE.search(s1.text))
        add_rule(
            3,
            "Hook Outcome/Tension Clarity",
            ok,
            [] if ok else [s1.line],
            "Hook states clear outcome/tension." if ok else "Hook lacks concrete payoff, contrast, number, or tension.",
            "Add a specific number, contrast, question, or outcome verb to line 1.",
        )

    # 4. Lock-In Zone Presence (Lines 2-4)
    lockin_sents = sentences[1:4]
    if not lockin_sents:
        add_rule(
            4,
            "Lock-In Zone Presence (Lines 2-4)",
            False,
            [s1.line] if s1 else [],
            "Missing sentences 2-4 to reinforce the hook.",
            "Add 2-3 sentences after the hook that tease proof, contrast, or a named concept.",
        )
    else:
        lockin_text = " ".join(s.text for s in lockin_sents)
        ok = bool(LOCKIN_RE.search(lockin_text))
        add_rule(
            4,
            "Lock-In Zone Presence (Lines 2-4)",
            ok,
            [] if ok else [s.line for s in lockin_sents],
            "Lock-In Zone reinforces hook." if ok else "Sentences 2-4 lack proof, contrast, transformation, or named-concept reinforcement.",
            "Reinforce the hook in lines 2-4 using proof, contrast, objection handling, or a named concept.",
        )

    # 5. Named Method by Line 3
    first_three = sentences[:3]
    method_ok = any(NAMED_METHOD_RE.search(s.text) for s in first_three)
    add_rule(
        5,
        "Named Method by Line 3",
        method_ok,
        [] if method_ok else ([first_three[-1].line] if first_three else []),
        "Named method/concept introduced within first 3 sentences." if method_ok else "No named framework, rule, method, or quoted concept in the first 3 sentences.",
        "Name your framework, rule, method, loop, or quoted concept by sentence 3.",
    )

    # 6. Sentence Rhythm Variance
    rhythm_flags: list[int] = []
    for i in range(len(sentences) - 2):
        window = sentences[i : i + 3]
        counts = [s.word_count for s in window]
        if max(counts) - min(counts) <= 3:
            rhythm_flags.extend(s.line for s in window)
    rhythm_ok = len(sentences) >= 3 and not rhythm_flags
    add_rule(
        6,
        "Sentence Rhythm Variance",
        rhythm_ok,
        rhythm_flags,
        "Good sentence length variation."
        if rhythm_ok
        else (
            "Need at least 3 sentences to evaluate rhythm variance."
            if len(sentences) < 3
            else "Found 3+ consecutive sentences within ±3 words of each other."
        ),
        "Alternate punchy short sentences (4-7 words) with medium sentences (10-16 words).",
    )

    # 7. Single-Sentence Ceiling
    long_flags = [s.line for s in sentences if s.word_count > 20]
    ceiling_ok = bool(sentences) and not long_flags
    add_rule(
        7,
        "Single-Sentence Ceiling",
        ceiling_ok,
        long_flags,
        "All sentences are <= 20 words."
        if ceiling_ok
        else ("No sentences found." if not sentences else f"Found {len(long_flags)} sentence(s) exceeding 20 words."),
        "Split sentences over 20 words into two tighter beats.",
    )

    # 8. Filler & Hedge Word Check
    banned = list(DEFAULT_FILLERS)
    if rulebook_anti_words:
        for w in rulebook_anti_words:
            lw = w.strip().lower()
            if lw and lw not in banned:
                banned.append(lw)
    filler_re = re.compile(
        r"\b(?:" + "|".join(re.escape(w) for w in banned) + r")\b",
        re.IGNORECASE,
    )
    filler_flags: list[int] = []
    matched_fillers: list[str] = []
    for s in sentences:
        found = filler_re.findall(s.text)
        if found:
            filler_flags.append(s.line)
            matched_fillers.extend(w.lower() for w in found)
    unique_fillers = sorted(set(matched_fillers))
    filler_ok = bool(sentences) and not filler_flags
    add_rule(
        8,
        "Filler & Hedge Word Check",
        filler_ok,
        filler_flags,
        "No filler or anti-words found."
        if filler_ok
        else ("No text to check." if not sentences else f"Flagged filler/anti-words: {', '.join(unique_fillers)}."),
        "Delete filler qualifiers and rulebook anti-words for sharper delivery.",
    )

    # 9. Multi-Block Body Structure
    body_blocks = {s.block_idx for s in sentences[1:-1]} if len(sentences) > 2 else set()
    multi_block_ok = len(body_blocks) >= 2
    add_rule(
        9,
        "Multi-Block Body Structure",
        multi_block_ok,
        [] if multi_block_ok else ([sentences[1].line] if len(sentences) > 1 else []),
        f"Detected {len(body_blocks)} distinct body block(s)." if multi_block_ok else f"Only {len(body_blocks)} body block detected (need at least 2).",
        "Structure the body into at least 2 distinct blocks delivering separate insights.",
    )

    # 10. Mid-Script Rehook (~20-25s mark, 45-95 words)
    mid_candidates = [
        s
        for s in sentences[1:-1]
        if (s.start_word_idx + s.word_count) >= 45 and (s.start_word_idx + 1) <= 95
    ]
    rehook_ok = any(REHOOK_RE.search(s.text) for s in mid_candidates)
    add_rule(
        10,
        "Mid-Script Rehook (~20-25s mark)",
        rehook_ok,
        [] if rehook_ok else ([mid_candidates[0].line] if mid_candidates else []),
        "Mid-script curiosity-reset transition found." if rehook_ok else "No mid-script rehook or transition cue found in the 45-95 word (~20-25s) window.",
        "Add a curiosity-reset transition (e.g., 'But here's the catch...', 'Here's why...', or a mid-script question) between words 45 and 95.",
    )

    # 11. Aligned Value-Ramp CTA
    cta_sents = sentences[-2:] if sentences else []
    cta_ok = any(CTA_RE.search(s.text) for s in cta_sents)
    add_rule(
        11,
        "Aligned Value-Ramp CTA",
        cta_ok,
        [] if cta_ok else ([cta_sents[-1].line] if cta_sents else []),
        "Aligned value-ramp CTA present." if cta_ok else "Final lines lack a clear net-give CTA.",
        "End with a topic-aligned value-ramp CTA (e.g., comment for the guide, grab the checklist, try this next).",
    )

    # 12. Short-Form Word Budget
    budget_ok = min_words <= total_words <= max_words
    add_rule(
        12,
        "Short-Form Word Budget",
        budget_ok,
        [] if budget_ok else ([sentences[-1].line] if sentences else []),
        f"Word count is {total_words} (~{estimated_seconds}s; target {min_words}-{max_words} words).",
        f"Adjust script length to fall between {min_words} and {max_words} spoken words.",
    )

    # 13. Hygiene & Read-Aloud Cleanliness
    hygiene_flags: list[int] = []
    hygiene_notes: list[str] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if PLACEHOLDER_RE.search(raw):
            hygiene_flags.append(lineno)
            hygiene_notes.append(f"placeholder on line {lineno}")
    for lineno, cleaned in spoken_lines:
        if DUP_WORD_RE.search(cleaned):
            hygiene_flags.append(lineno)
            hygiene_notes.append(f"duplicate word on line {lineno}")
        if not TERMINAL_PUNCT_RE.search(cleaned):
            hygiene_flags.append(lineno)
            hygiene_notes.append(f"missing terminal punctuation on line {lineno}")
    hygiene_ok = bool(spoken_lines) and not hygiene_flags
    add_rule(
        13,
        "Hygiene & Read-Aloud Cleanliness",
        hygiene_ok,
        hygiene_flags,
        "Clean read-aloud hygiene."
        if hygiene_ok
        else ("Script is empty." if not spoken_lines else f"Issues: {'; '.join(hygiene_notes)}."),
        "Remove leftover [PLACEHOLDER] brackets, fix duplicate words, and end every spoken line with punctuation.",
    )

    score = sum(1 for r in rules if r["passed"])
    return {
        "score": score,
        "max_score": 13,
        "word_count": total_words,
        "estimated_seconds": estimated_seconds,
        "rules": rules,
    }


def format_scorecard(result: dict) -> str:
    lines = [
        f"Script Audit Scorecard: {result['score']}/{result['max_score']} "
        f"({result['word_count']} words, ~{result['estimated_seconds']}s)",
        "-" * 60,
    ]
    for r in result["rules"]:
        status = "PASS" if r["passed"] else "FAIL"
        line_info = f" [lines: {', '.join(map(str, r['flagged_lines']))}]" if r["flagged_lines"] else ""
        lines.append(f"[{status}] {r['id']:2d}. {r['name']}{line_info} — {r['details']}")
        if not r["passed"] and r["suggestion"]:
            lines.append(f"       Fix: {r['suggestion']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a short-form script against 13 rules.")
    parser.add_argument("script", type=Path, help="Path to the Markdown script file.")
    parser.add_argument("--rulebook", type=Path, default=None, help="Optional path to copywriting_rulebook.md.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report.")
    parser.add_argument("--min-words", type=int, default=130, help="Minimum spoken words (default: 130).")
    parser.add_argument("--max-words", type=int, default=260, help="Maximum spoken words (default: 260).")
    parser.add_argument("--no-fail", action="store_true", help="Always exit with code 0.")
    args = parser.parse_args(argv)

    text = args.script.read_text(encoding="utf-8")
    anti_words = load_rulebook_anti_words(args.rulebook) if args.rulebook else None
    result = audit_text(
        text,
        rulebook_anti_words=anti_words,
        min_words=args.min_words,
        max_words=args.max_words,
    )

    if args.as_json:
        print(json.dumps(result, indent=2))
    else:
        print(format_scorecard(result))

    if args.no_fail or result["score"] == result["max_score"]:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
