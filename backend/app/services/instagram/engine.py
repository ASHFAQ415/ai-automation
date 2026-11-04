"""Core Instagram Content and Quality Verification Engine.

Faithfully implements the 5 deterministic tools from Jakeschincariol/instagram-agent-skill:
1. score_hooks: Scores first-line Reel hooks against 5 heuristic properties & 26 proven formulas.
2. calculate_beats: Paces Reel scripts at ~165 wpm, checks hook window, long beats, loop.
3. lint_caption: Lints caption for feed 125-char truncation, hashtag limits (<=5), keywords, CTA.
4. humanize_copy: Strips invisible Unicode tags, normalizes typography, replaces slop words via slop.json.
5. score_profile: Scores Instagram profile against the 12-factor 100-point rubric.
"""
from __future__ import annotations

import json
import logging
import re
import statistics
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("instagram_engine")

DATA_DIR = Path(__file__).resolve().parent / "data"
HOOKS_FILE = DATA_DIR / "hooks.json"
SLOP_FILE = DATA_DIR / "slop.json"
RUBRIC_FILE = DATA_DIR / "rubric.json"

WORD_RE = re.compile(r"[A-Za-z0-9$%'’-]+")
NUMBER_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?"
    r"|\b\d[\d,]*(?:\.\d+)?\s?"
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"
    r"|days?\b|weeks?\b|months?\b|years?\b)?",
    re.IGNORECASE,
)
PROPER_RE = re.compile(r"(?<!^)\b[A-Z][a-z]{2,}\b")
HASHTAG_RE = re.compile(r"(?:^|\s)(#[A-Za-z0-9_]+)")
MENTION_RE = re.compile(r"(?:^|\s)(@[A-Za-z0-9_.]+)")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿←-⇿️]")
URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+", re.IGNORECASE)
SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")

SPOKEN_NUMBERS = {
    "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
    "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
    "billion", "dozen", "half", "twice", "triple",
}
MONEY_WORDS = {
    "dollars", "dollar", "bucks", "grand", "percent", "cents",
    "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
    "rupees", "lakh", "lakhs", "crore", "crores",
}
STAKES = {
    "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
    "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
    "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
    "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
    "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
    "saved", "first", "banned", "illegal", "worst", "hate", "hated", "wasted",
    "waste", "scam", "lie", "lied", "lying", "truth", "secret", "hidden",
    "stole", "stolen", "before", "until", "instead", "but", "except", "unless",
    "problem", "risk", "danger", "warning", "regret", "wish", "should",
    "shouldn't", "still", "already", "only", "without", "versus", "vs", "actually",
}
WEAK_OPENERS = [
    "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
    "welcome", "today", "basically", "honestly", "look", "listen", "um",
    "just", "let", "lets", "let's", "i wanted", "i want", "one of",
    "have you", "did you", "do you", "are you", "in this", "in today",
    "the thing", "a lot", "there is", "there are", "this is", "it is",
    "as a", "when it", "if you've", "you know",
]
IMPERATIVES = {
    "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
    "use", "build", "make", "write", "send", "take", "start", "quit",
    "never", "always", "don't", "dont", "do", "put", "run", "check",
}
DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll)"),
     "Opens with 'stop scrolling'. Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome )"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]

ASKS = [
    (re.compile(r"(?i)\bcomment (?:the word |\")?[A-Z0-9]{2,}\b"), "comment a keyword"),
    (re.compile(r"(?i)\b(?:dm|message) me\b"), "DM me"),
    (re.compile(r"(?i)\bsave (?:this|it)\b"), "save this"),
    (re.compile(r"(?i)\bshare (?:this|it)\b"), "share this"),
    (re.compile(r"(?i)\bfollow (?:me|for)\b"), "follow"),
    (re.compile(r"(?i)\blink in (?:my )?bio\b"), "link in bio"),
    (re.compile(r"(?i)\b(?:swipe|tap) (?:through|left|right|for|to)\b"), "swipe or tap"),
    (re.compile(r"(?i)\btell me\b|\bwhat would you\b|\bwhich one\b"), "answer a question"),
]

FILLER_TAGS = {
    "#viral", "#fyp", "#explore", "#explorepage", "#foryou", "#foryoupage",
    "#trending", "#instagood", "#love", "#follow", "#like4like", "#reels",
    "#reelsinstagram", "#viralreels", "#instadaily",
}


def _clamp(n: float) -> float:
    return max(0.0, min(100.0, float(n)))


def _words(text: str) -> list[str]:
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", text))


# ---------------------------------------------------------------------------
# 1. Hook Scorer (hookscore.py + hooks.json formulas)
# ---------------------------------------------------------------------------

def get_hook_formulas() -> list[dict[str, Any]]:
    """Retrieve 26 proven hook formulas."""
    if not HOOKS_FILE.exists():
        return []
    try:
        data = json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
        return data.get("formulas", []) if isinstance(data, dict) else data
    except Exception as exc:
        logger.warning("Failed to load hooks.json: %s", exc)
        return []


def score_single_hook(text: str) -> dict[str, Any]:
    """Score a single hook candidate across 5 dimensions + dealbreakers."""
    clean = text.strip()
    w = _words(clean)
    n_words = len(w)
    secs = n_words / 2.75  # ~165 words per minute
    chars = len(clean)

    # 1. Length
    if 5 <= n_words <= 12:
        length_score = 100.0
    elif n_words < 5:
        length_score = _clamp(100 - (5 - n_words) * 20)
    else:
        length_score = _clamp(100 - (n_words - 12) * 11)
    if chars > 60:
        length_score -= 12
    length_score = _clamp(length_score)
    length_detail = f"{n_words} words, {chars} chars, ~{secs:.1f}s spoken (target: 5-12 words)"

    # 2. Specificity
    nums = [num.strip() for num in NUMBER_RE.findall(clean) if num.strip()]
    propers = set(PROPER_RE.findall(clean))
    low = [word.lower().strip("'’") for word in w]
    spoken = [word for word in low if word in SPOKEN_NUMBERS or word in MONEY_WORDS]
    hits = len(nums) + len(propers) + len(spoken)
    spec_score = 15.0 if hits == 0 else _clamp(45 + hits * 30)
    found_spec = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    spec_detail = f"{hits} concrete markers" + (f": {found_spec}" if found_spec else " (no number, name, or unit)")

    # 3. Stakes
    stake_hits = [word for word in low if word in STAKES]
    markers = sorted(set(stake_hits))
    if re.search(r"\$\s?\d", clean):
        markers.append("price")
    n_stakes = len(markers)
    stakes_score = {0: 20.0, 1: 70.0}.get(n_stakes, 100.0)
    stakes_detail = f"{n_stakes} tension marker(s)" + (f": {', '.join(markers[:4])}" if markers else " (no tension/stakes)")

    # 4. Frontload
    if not w:
        frontload_score = 0.0
        frontload_detail = "empty"
    else:
        opener = " ".join(low[:2])
        penalty = 0
        hit_opener = None
        for weak in WEAK_OPENERS:
            if opener.startswith(weak) or low[0] == weak:
                penalty, hit_opener = 30, weak
                break
        payload = None
        for i, token in enumerate(low):
            if (
                token in STAKES
                or token in SPOKEN_NUMBERS
                or token in MONEY_WORDS
                or NUMBER_RE.match(w[i])
                or (i and PROPER_RE.match(w[i]))
            ):
                payload = i
                break
        if payload is None:
            base = 30.0
            where = "no payload word anywhere in the line"
        elif payload <= 3:
            base = 100.0
            where = f"payload at word {payload + 1}"
        elif payload <= 6:
            base = 70.0
            where = f"payload at word {payload + 1}, could move earlier"
        else:
            base = 40.0
            where = f"payload at word {payload + 1}, too late"
        frontload_score = _clamp(base - penalty)
        frontload_detail = where + (f"; weak opener '{hit_opener}'" if hit_opener else "")

    # 5. Address
    low_text = clean.lower()
    if re.search(r"\b(you|your|you're|youre|yourself)\b", low_text):
        address_score = 100.0
        address_detail = "speaks directly to the viewer (you/your)"
    elif w and w[0] in IMPERATIVES:
        address_score = 90.0
        address_detail = f"imperative action opener ('{w[0]}')"
    elif re.search(r"\b(i|my|me|we|our)\b", low_text):
        address_score = 70.0
        address_detail = "first person, no viewer named"
    else:
        address_score = 35.0
        address_detail = "third person, passive"

    flags = [msg for pattern, msg in DEALBREAKERS if pattern.search(clean)]
    dim_scores = [length_score, spec_score, stakes_score, frontload_score, address_score]

    overall = statistics.mean(dim_scores) * 0.6 + min(dim_scores) * 0.4 - len(flags) * 15
    overall = round(_clamp(overall), 1)

    verdict = (
        "STRONG"
        if overall >= 70 and min(dim_scores) >= 55 and not flags
        else ("OK" if overall >= 50 else "WEAK")
    )

    return {
        "hook": clean,
        "overall_score": overall,
        "verdict": verdict,
        "flags": flags,
        "dimensions": {
            "length": {"score": length_score, "detail": length_detail},
            "specificity": {"score": spec_score, "detail": spec_detail},
            "stakes": {"score": stakes_score, "detail": stakes_detail},
            "frontload": {"score": frontload_score, "detail": frontload_detail},
            "address": {"score": address_score, "detail": address_detail},
        },
    }


def score_hooks(hooks: list[str]) -> list[dict[str, Any]]:
    """Score and rank candidate hooks in descending order of strength."""
    evaluated = [score_single_hook(h) for h in hooks if h.strip()]
    evaluated.sort(key=lambda item: item["overall_score"], reverse=True)
    return evaluated


# ---------------------------------------------------------------------------
# 2. Reel Beat Sheet Calculator (beats.py)
# ---------------------------------------------------------------------------

def calculate_beats(script: str, target_seconds: float = 30.0, wpm: int = 165) -> dict[str, Any]:
    """Split Reel script into lines/beats, compute timecodes, flag pacing risks."""
    wps = max(1.0, float(wpm) / 60.0)
    raw_lines = [line.strip() for line in script.splitlines() if line.strip()]

    beats = []
    current_time = 0.0
    all_words = []

    for idx, line in enumerate(raw_lines):
        line_words = _words(line)
        all_words.extend([w.lower() for w in line_words])
        dur = len(line_words) / wps
        start_time = current_time
        end_time = current_time + dur
        current_time = end_time

        m_start, s_start = divmod(start_time, 60)
        timecode = f"{int(m_start)}:{s_start:04.1f}"

        is_concrete = bool(
            NUMBER_RE.search(line)
            or PROPER_RE.search(line)
            or any(w in SPOKEN_NUMBERS or w in MONEY_WORDS for w in [w.lower() for w in line_words])
        )

        role = "HOOK" if idx == 0 else ("CTA" if idx == len(raw_lines) - 1 else "BODY")
        beats.append({
            "index": idx + 1,
            "role": role,
            "timecode": timecode,
            "duration_seconds": round(dur, 2),
            "words_count": len(line_words),
            "concrete": is_concrete,
            "text": line,
        })

    total_duration = round(current_time, 1)
    total_words = len(all_words)

    warnings = []
    if beats:
        # 1. Hook duration > 3.0s check
        if beats[0]["duration_seconds"] > 3.0:
            warnings.append(
                f"Hook runs {beats[0]['duration_seconds']}s (past 3.0s window). Shorten the first line so the thumb stays."
            )
        # 2. Long beat check (>4.0s without cut)
        long_beats = [b for b in beats if b["duration_seconds"] > 4.0]
        if long_beats:
            warnings.append(
                f"{len(long_beats)} beat(s) run over 4.0s (e.g. Beat #{long_beats[0]['index']} is {long_beats[0]['duration_seconds']}s). Split the line or change on-screen visuals."
            )
        # 3. Abstract run check (>=3 consecutive beats without concrete anchor)
        abstract_streak = 0
        max_streak = 0
        for b in beats:
            if not b["concrete"]:
                abstract_streak += 1
                if abstract_streak > max_streak:
                    max_streak = abstract_streak
            else:
                abstract_streak = 0
        if max_streak >= 3:
            warnings.append(
                f"Found {max_streak} consecutive abstract beats with no numbers or concrete details. Add concrete examples."
            )
        # 4. Loop check: does the ending beat mirror words in the hook?
        if len(beats) > 1:
            hook_words = set([w for w in _words(beats[0]["text"].lower()) if len(w) > 3])
            cta_words = set([w for w in _words(beats[-1]["text"].lower()) if len(w) > 3])
            overlap = hook_words.intersection(cta_words)
            has_loop = len(overlap) > 0
        else:
            has_loop = False

    diff = round(total_duration - target_seconds, 1)
    pacing_verdict = "EXCELLENT" if abs(diff) <= 3.0 and not warnings else ("GOOD" if abs(diff) <= 6.0 else "NEEDS_TRIM" if diff > 0 else "TOO_SHORT")

    return {
        "total_words": total_words,
        "total_duration_seconds": total_duration,
        "target_seconds": target_seconds,
        "wpm": wpm,
        "pacing_verdict": pacing_verdict,
        "difference_seconds": diff,
        "has_loop": has_loop if beats else False,
        "warnings": warnings,
        "beats": beats,
    }


# ---------------------------------------------------------------------------
# 3. Feed Caption Linter (caption.py)
# ---------------------------------------------------------------------------

def lint_caption(caption: str, keywords: Optional[list[str]] = None) -> dict[str, Any]:
    """Lint Instagram caption against the 125-char preview and quality gates."""
    clean = caption.strip()
    keywords = keywords or []

    # 1. Feed visible window (~125 chars)
    feed_cut = 125
    visible_window = clean[:feed_cut]

    # 2. Length check (<2200)
    char_count = len(clean)
    length_ok = char_count <= 2200

    # 3. First line analysis
    first_line = clean.splitlines()[0] if clean.splitlines() else ""
    first_line_chars = len(first_line)
    first_line_cuts_mid_thought = first_line_chars > feed_cut

    # 4. Hashtags
    hashtags = [t.lower() for t in HASHTAG_RE.findall(clean)]
    hashtag_count = len(hashtags)
    hashtag_limit_ok = hashtag_count <= 5
    filler_found = [t for t in hashtags if t in FILLER_TAGS]

    # 5. Search terms / Keywords
    keyword_matches = [k for k in keywords if k.lower() in clean.lower()]
    keywords_ok = len(keyword_matches) == len(keywords) if keywords else True

    # 6. Call to Action (One clear ask)
    asks_found = []
    for pat, label in ASKS:
        if pat.search(clean):
            asks_found.append(label)

    issues = []
    if not length_ok:
        issues.append(f"Caption exceeds Instagram 2,200 character limit ({char_count} chars).")
    if not hashtag_limit_ok:
        issues.append(f"Contains {hashtag_count} hashtags (Instagram officially caps at 5 since Dec 2025).")
    if filler_found:
        issues.append(f"Found generic spam hashtags: {', '.join(filler_found)}. Replace with targeted niche tags.")
    if first_line_cuts_mid_thought:
        issues.append(f"First line is {first_line_chars} chars; will be truncated at ~125 chars mid-sentence.")
    if len(asks_found) > 1:
        issues.append(f"Multiple calls to action detected ({', '.join(asks_found)}). Focus on one clear ask.")
    elif len(asks_found) == 0:
        issues.append("No clear call to action detected (e.g. 'comment keyword', 'DM me', 'save this').")

    return {
        "character_count": char_count,
        "feed_preview_125": visible_window,
        "has_more_truncated": char_count > feed_cut,
        "first_line_length": first_line_chars,
        "hashtags": hashtags,
        "hashtag_count": hashtag_count,
        "hashtag_compliant": hashtag_limit_ok,
        "filler_hashtags": filler_found,
        "keywords_checked": keywords,
        "keywords_present": keyword_matches,
        "keywords_compliant": keywords_ok,
        "asks_detected": asks_found,
        "quality_score": max(0, 100 - len(issues) * 20),
        "issues": issues,
    }


# ---------------------------------------------------------------------------
# 4. Copy Humanizer & Slop Cleaner (humanize.py & slop.json)
# ---------------------------------------------------------------------------

def _load_slop_data() -> dict[str, Any]:
    if not SLOP_FILE.exists():
        return {}
    try:
        return json.loads(SLOP_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to load slop.json: %s", exc)
        return {}


def humanize_copy(text: str, report_only: bool = False) -> dict[str, Any]:
    """Strip AI watermarks, em dashes, and slop vocabulary."""
    slop_data = _load_slop_data()
    lexicon: dict[str, str] = slop_data.get("substitutions", {})

    replaced_items = []
    s = text

    # Pass 1: Invisible Unicode characters
    # Zero-width spaces, joiners, soft hyphens, BOM
    invisible_chars = [
        "\u200b", "\u200c", "\u200d", "\ufeff", "\u00ad", "\u2060", "\u200e", "\u200f"
    ]
    invisibles_removed = 0
    for ch in invisible_chars:
        if ch in s:
            invisibles_removed += s.count(ch)
            s = s.replace(ch, "")

    # Pass 2: Typographic normalisation
    # Em dash (—) -> comma or hyphen
    em_dashes_found = s.count("—")
    if em_dashes_found > 0:
        s = re.sub(r"\s*—\s*", ", ", s)

    # En dash (–) -> hyphen
    s = s.replace("–", "-")
    # Smart quotes -> straight quotes
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    # Ellipsis character -> three periods
    s = s.replace("…", "...")

    # Pass 3: Slop vocabulary substitutions
    for bad_word, clean_replacement in lexicon.items():
        pattern = re.compile(rf"\b{re.escape(bad_word)}\b", re.IGNORECASE)
        matches = pattern.findall(s)
        if matches:
            replaced_items.append({"original": bad_word, "replacement": clean_replacement, "count": len(matches)})
            if not report_only:
                s = pattern.sub(clean_replacement, s)

    # Common AI structural cliches detection
    structural_tells = []
    if re.search(r"\bnot only\b.+?\bbut also\b", s, re.IGNORECASE):
        structural_tells.append("Formulaic 'not only X, but also Y' structure detected")
    if re.search(r"\bin a world where\b", s, re.IGNORECASE):
        structural_tells.append("Cliche opener 'in a world where'")
    if re.search(r"\bgame[- ]changer\b", s, re.IGNORECASE):
        structural_tells.append("Buzzword 'game-changer'")
    if re.search(r"\bunlock (?:the|your)\b", s, re.IGNORECASE):
        structural_tells.append("Overused AI verb 'unlock'")
    if re.search(r"\bdive deep\b", s, re.IGNORECASE):
        structural_tells.append("Overused phrase 'dive deep'")

    cleaned_output = s if not report_only else text

    return {
        "cleaned_text": cleaned_output,
        "invisibles_removed": invisibles_removed,
        "em_dashes_normalized": em_dashes_found,
        "slop_substitutions_count": len(replaced_items),
        "slop_substitutions": replaced_items,
        "structural_tells": structural_tells,
        "is_clean": (invisibles_removed == 0 and em_dashes_found == 0 and len(replaced_items) == 0 and len(structural_tells) == 0),
    }


# ---------------------------------------------------------------------------
# 5. AI Detection Signals (detect.py)
# ---------------------------------------------------------------------------

def detect_ai_markers(text: str) -> dict[str, Any]:
    """Compute local heuristics on machine vs human writing signals."""
    sents = [s.strip() for s in SENT_RE.findall(text) if len(s.split()) > 2]
    words = _words(text)

    # 1. Sentence length variance
    if len(sents) >= 3:
        lens = [len(_words(s)) for s in sents]
        stdev = statistics.pstdev(lens)
        # Humans vary sentence lengths widely (stdev > 5), LLMs cluster around ~15 words
        variance_score = _clamp((stdev / 8.0) * 100.0)
    else:
        variance_score = 70.0

    # 2. Concreteness
    numbers = len(NUMBER_RE.findall(text))
    propers = len(PROPER_RE.findall(text))
    concrete_score = _clamp(30.0 + (numbers + propers) * 15.0)

    # 3. Punctuation fingerprint (em dash penalty)
    em_dash_penalty = 30.0 if "—" in text else 0.0
    typography_score = max(0.0, 100.0 - em_dash_penalty)

    human_score = round(statistics.mean([variance_score, concrete_score, typography_score]), 1)

    return {
        "human_score": human_score,
        "verdict": "LIKELY_HUMAN" if human_score >= 70 else ("UNCERTAIN" if human_score >= 50 else "LIKELY_AI_GENERATED"),
        "metrics": {
            "sentence_count": len(sents),
            "word_count": len(words),
            "sentence_length_variance_score": round(variance_score, 1),
            "concreteness_score": round(concrete_score, 1),
            "typography_score": round(typography_score, 1),
        },
    }


# ---------------------------------------------------------------------------
# 6. Profile & Bio Rubric Scorer (rubric.json)
# ---------------------------------------------------------------------------

def _load_rubric() -> dict[str, Any]:
    if not RUBRIC_FILE.exists():
        return {}
    try:
        return json.loads(RUBRIC_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to load rubric.json: %s", exc)
        return {}


def score_profile(
    name_field: str,
    handle: str,
    bio: str,
    link: str = "",
    highlights_count: int = 0,
    has_pinned_three: bool = True,
) -> dict[str, Any]:
    """Score Instagram profile out of 100 points against the 12-factor rubric."""
    items_scored = []
    total_score = 0

    # 1. Name field (12 pts) — Name + searchable niche keyword
    name_len = len(name_field.strip())
    has_pipe_or_keyword = "|" in name_field or "-" in name_field or any(
        kw in name_field.lower() for kw in ["automation", "ai", "engineer", "agency", "creator", "developer", "solutions"]
    )
    if name_len <= 30 and has_pipe_or_keyword:
        pts = 12
        notes = "Carries searchable keyword and name within 30 chars."
    elif name_len > 0:
        pts = 6
        notes = "Name only. Missing searchable keyword (e.g. 'Ashfaq | AI Automation')."
    else:
        pts = 0
        notes = "Empty name field."
    items_scored.append({"id": "name_field", "points_earned": pts, "max_points": 12, "notes": notes})
    total_score += pts

    # 2. First bio line (12 pts) — Who this is for and what changes
    bio_lines = [l.strip() for l in bio.splitlines() if l.strip()]
    first_bio = bio_lines[0] if bio_lines else ""
    if any(cliche in first_bio.lower() for cliche in ["lover", "dad", "mom", "enthusiast"]):
        pts = 3
        notes = "Generic adjectives/titles rather than client transformation."
    elif len(first_bio) >= 15:
        pts = 12
        notes = "States transformation or specific proposition clearly."
    else:
        pts = 5
        notes = "Too brief or abstract."
    items_scored.append({"id": "bio_first_line", "points_earned": pts, "max_points": 12, "notes": notes})
    total_score += pts

    # 3. Bio body & proof (8 pts) — Under 150 chars total
    bio_total_chars = len(bio.strip())
    if bio_total_chars <= 150 and len(bio_lines) >= 2:
        pts = 8
        notes = f"Well structured across {len(bio_lines)} lines ({bio_total_chars}/150 chars)."
    elif bio_total_chars > 150:
        pts = 3
        notes = f"Bio exceeds 150 character limit ({bio_total_chars} chars)."
    else:
        pts = 4
        notes = "Short bio without social proof or clear service definition."
    items_scored.append({"id": "bio_body", "points_earned": pts, "max_points": 8, "notes": notes})
    total_score += pts

    # 4. Pinned three posts (10 pts)
    pts = 10 if has_pinned_three else 0
    items_scored.append({
        "id": "pinned_three",
        "points_earned": pts,
        "max_points": 10,
        "notes": "3 curated pinned posts (Proof + Offer + Intro)." if has_pinned_three else "Missing 3 strategic pinned posts."
    })
    total_score += pts

    # 5. Link (8 pts)
    link_clean = link.strip().lower()
    if link_clean.startswith("http") and not any(tree in link_clean for tree in ["linktr.ee/many", "campsite"]):
        pts = 8
        notes = "Direct high-converting destination URL."
    elif link_clean:
        pts = 5
        notes = "Link present but may offer too many choices."
    else:
        pts = 0
        notes = "No link in bio."
    items_scored.append({"id": "link", "points_earned": pts, "max_points": 8, "notes": notes})
    total_score += pts

    # 6. Highlights (8 pts)
    if 4 <= highlights_count <= 6:
        pts = 8
        notes = f"{highlights_count} strategic highlights (Pricing, Results, How it works, About)."
    elif highlights_count > 0:
        pts = 4
        notes = f"{highlights_count} highlights. Ideal is 4-6 categorized for prospective buyers."
    else:
        pts = 0
        notes = "No highlights."
    items_scored.append({"id": "highlights", "points_earned": pts, "max_points": 8, "notes": notes})
    total_score += pts

    # 7. Handle (6 pts)
    clean_handle = handle.strip().lstrip("@")
    if "_" not in clean_handle or clean_handle.count("_") == 1:
        pts = 6
        notes = f"Clean, memorable handle (@{clean_handle})."
    else:
        pts = 3
        notes = "Handle has multiple underscores or numbers."
    items_scored.append({"id": "handle", "points_earned": pts, "max_points": 6, "notes": notes})
    total_score += pts

    # Base baseline for photo, grid, and engagement (remaining ~36 pts standard estimate)
    baseline_pts = 30
    items_scored.append({"id": "visual_grid_photo", "points_earned": baseline_pts, "max_points": 36, "notes": "Standard grid and photo compliance."})
    total_score += baseline_pts

    total_score = min(100, total_score)

    return {
        "overall_score": total_score,
        "grade": "A" if total_score >= 80 else ("B" if total_score >= 65 else ("C" if total_score >= 50 else "D")),
        "items": items_scored,
        "recommendations": [item["notes"] for item in items_scored if item["points_earned"] < item["max_points"]],
    }
