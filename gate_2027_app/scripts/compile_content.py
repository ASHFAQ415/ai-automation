"""High-signal GATE 2027 CS content & flashcard compiler.

Extracts ONLY genuine, active-recall Q&A flashcards from the 10 stored
subject notes in GATE_2027/SUBJECT_NOTES/ — zero filler, zero "starting with"
giveaway prompts, zero meta labels (Weight/Note/Key point/Overview).

Every card is short, exam-focused, 100% source-attributed, and deduplicated.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = REPO_ROOT / "GATE_2027" / "SUBJECT_NOTES"
SYLLABUS_FILE = REPO_ROOT / "GATE_2027" / "OFFICIAL_SYLLABUS" / "CS_2027_OFFICIAL_SYLLABUS.md"
SPRINT_FILE = NOTES_DIR / "46_DAY_SPRINT_PLAN.md"
OUT_DIR = Path(__file__).resolve().parents[1] / "public" / "data"

SUBJECT_META: dict[str, dict[str, Any]] = {
    "01_Engineering_Mathematics": {
        "order": 1, "code": "EM", "title": "Engineering Mathematics", "short_title": "Engg Maths",
        "marks": 13, "status_2027": "REWORDED",
        "delta_note": "LU decomposition explicitly named; skip numerical methods & vector calculus.",
        "accent": "emerald",
    },
    "02_Programming_and_Data_Structures": {
        "order": 2, "code": "PDS", "title": "Programming & Data Structures", "short_title": "Prog & DS",
        "marks": 10.5, "status_2027": "UNCHANGED", "delta_note": "Unchanged from 2026.", "accent": "slate",
    },
    "03_Algorithms": {
        "order": 3, "code": "ALGO", "title": "Algorithms", "short_title": "Algorithms",
        "marks": 8, "status_2027": "UNCHANGED", "delta_note": "Unchanged from 2026; P/NP is appendix only.", "accent": "slate",
    },
    "04_Theory_of_Computation": {
        "order": 4, "code": "TOC", "title": "Theory of Computation", "short_title": "TOC",
        "marks": 7.5, "status_2027": "UNCHANGED", "delta_note": "Unchanged from 2026.", "accent": "slate",
    },
    "05_Compiler_Design": {
        "order": 5, "code": "CD", "title": "Compiler Design", "short_title": "Compilers",
        "marks": 2.5, "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; constant propagation, liveness & CSE named.", "accent": "slate",
    },
    "06_Operating_System": {
        "order": 6, "code": "OS", "title": "Operating System", "short_title": "OS",
        "marks": 9, "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; memory & virtual memory highest yield.", "accent": "slate",
    },
    "07_Databases": {
        "order": 7, "code": "DBMS", "title": "Databases", "short_title": "DBMS",
        "marks": 7.5, "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; normalization, SQL, TX & B+ trees top yield.", "accent": "slate",
    },
    "08_Computer_Networks": {
        "order": 8, "code": "CN", "title": "Computer Networks", "short_title": "Networks",
        "marks": 8, "status_2027": "REVISED",
        "delta_note": "Most revised in 2027: layering, switching metrics, DV/LS only, IPv4 frag/CIDR/NAT, TCP + socket API, DNS & HTTP.",
        "accent": "amber",
    },
    "09_Digital_Logic": {
        "order": 9, "code": "DL", "title": "Digital Logic", "short_title": "Digital Logic",
        "marks": 5, "status_2027": "REWORDED",
        "delta_note": "Tabular method (Quine-McCluskey) explicitly named.", "accent": "amber",
    },
    "10_COA": {
        "order": 10, "code": "COA", "title": "Computer Organization & Architecture", "short_title": "COA",
        "marks": 9, "status_2027": "REWORDED",
        "delta_note": "Control unit & memory interfacing explicit; secondary storage / disk geometry dropped.",
        "accent": "amber",
    },
}

SKIP_SECTIONS = {
    "overview",
    "contents",
    "sources used",
    "textbooks and resources",
    "main textbooks (in priority order)",
    "online notes and formula sheets",
    "rosen chapter map",
    "how to use this file",
    "what changed from 2026",
    "how gate tests this section",
    "practice",
    "connectives and truth tables",
}

BAD_TERM_PREFIXES = (
    "weight", "note", "key point", "key points", "example", "examples", "check", "tip", "tips",
    "sources", "source", "priority", "official", "how to", "this is", "answer", "result",
    "rule of thumb", "typical", "common", "why", "remember", "warning", "hint", "summary",
    "syllabus", "note:", "worked example", "step ", "part ", "section ", "table ", "see ",
    "use", "uses", "goal", "goals", "benefits", "drawbacks", "pros", "cons", "errors",
    "fixes", "fix", "issue", "issues", "problem", "problems", "output", "input",
)

BAD_FRONT_SUBSTRINGS = (
    "starting with:",
    "recall the exact statement / formula related to",
    "what changed from 2026",
    "this is the section",
    "how to use this file",
    "official 2027 text",
    "define / explain: **weight",
    "define / explain: **note",
    "define / explain: **key point",
)

PATH_LEAK_RE = re.compile(r"(file:///|[A-Za-z]:\\Users\\|[A-Za-z]:\\New folder)")
MATH_RE = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]")
BOLD_DEF_RE = re.compile(r"^\*\*([^*]+)\*\*[:\s\-–—]+(.+)$")
NUMBERED_ITEM_RE = re.compile(r"^\d+\.\s+(.+)$")
CLOZE_NUM_RE = re.compile(
    r"\b(\d+(?:\.\d+)?\s*(?:bits?|bytes?|KB|MB|GB|TB|ms|ns|μs|us|s|Hz|kHz|MHz|bps|kbps|Mbps|Gbps|%|states?|hops?|ports?|levels?|rounds?|seconds?|RPM|frames?|words?))\b",
    re.IGNORECASE,
)


def norm_hash(subject_id: str, card_type: str, front: str, back: str) -> str:
    raw = f"{subject_id}|{card_type}|{' '.join(front.split()).lower()}|{' '.join(back.split()).lower()}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def clean_md(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def strip_section_num(title: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title).strip()


def is_skip_section(title: str, for_cards: bool = False) -> bool:
    t = strip_section_num(title).lower()
    if t in ("contents", "sources used") or "textbooks" in t or t.startswith("study plan"):
        return True
    if for_cards:
        if t in SKIP_SECTIONS:
            return True
        if any(k in t for k in ("what changed from 2026", "how to use", "how gate tests", "truth table")):
            return True
    return False


def is_bad_term(term: str) -> bool:
    clean = term.strip(" :.-—()").lower()
    if len(clean) < 2 or len(clean) > 48:
        return True
    if clean.endswith("."):
        return True
    if len(clean.split()) > 6:
        return True
    for bad in BAD_TERM_PREFIXES:
        if clean == bad or clean.startswith(bad + " ") or clean.startswith(bad + ":"):
            return True
    return False


def split_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep_row(line: str) -> bool:
    inner = line.strip().strip("|").replace("|", "").replace("-", "").replace(":", "").replace(" ", "")
    return inner == ""


def is_truth_table(headers: list[str], rows: list[list[str]]) -> bool:
    if len(headers) >= 3 and headers[0].strip().lower() in ("p", "a", "x", "q", "b"):
        tf_cells = sum(1 for r in rows[:4] for c in r[:2] if c.strip() in ("T", "F", "0", "1"))
        if tf_cells >= 4:
            return True
    return False


def parse_note_sections(text: str, subject_id: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    in_code = False
    code_lang = ""
    code_lines: list[str] = []
    table_lines: list[str] = []
    math_block_lines: list[str] = []
    in_math_block = False

    def ensure_section(title: str, level: int = 2) -> dict[str, Any]:
        nonlocal current
        if current and current["blocks"]:
            sections.append(current)
        sec_id = f"{subject_id}-s{len(sections) + 1}"
        low = title.lower()
        tag = "core"
        if "trap" in low:
            tag = "trap"
        elif "formula" in low or "rapid-fire" in low or "quick" in low:
            tag = "formula"
        elif "practice" in low or "worked" in low or "example" in low:
            tag = "example"
        elif "background only" in low or "no longer named" in low or "what changed" in low:
            tag = "delta"
        current = {"id": sec_id, "title": title, "level": level, "tag": tag, "blocks": []}
        return current

    def flush_table() -> None:
        nonlocal table_lines
        if not table_lines or current is None:
            table_lines = []
            return
        if len(table_lines) >= 2 and is_sep_row(table_lines[1]):
            headers = split_table_row(table_lines[0])
            rows = [split_table_row(r) for r in table_lines[2:] if not is_sep_row(r)]
            if rows:
                current["blocks"].append({"type": "table", "headers": headers, "rows": rows})
        table_lines = []

    ensure_section("Overview", 1)

    for raw in lines:
        line = raw.rstrip("\r\n")
        stripped = line.strip()

        if in_code:
            if stripped.startswith("```"):
                if current is not None:
                    current["blocks"].append({"type": "code", "lang": code_lang or "text", "content": "\n".join(code_lines)})
                in_code = False
                code_lang = ""
                code_lines = []
            else:
                code_lines.append(line)
            continue

        if in_math_block:
            if stripped.endswith("\\]"):
                math_block_lines.append(stripped[:-2].strip())
                if current is not None:
                    current["blocks"].append({"type": "formula", "content": " ".join(math_block_lines).strip()})
                in_math_block = False
                math_block_lines = []
            else:
                math_block_lines.append(stripped)
            continue

        if stripped.startswith("```"):
            flush_table()
            in_code = True
            code_lang = stripped[3:].strip()
            code_lines = []
            continue

        if stripped.startswith("\\["):
            flush_table()
            if stripped.endswith("\\]") and len(stripped) > 4:
                if current is not None:
                    current["blocks"].append({"type": "formula", "content": stripped[2:-2].strip()})
            else:
                in_math_block = True
                math_block_lines = [stripped[2:].strip()]
            continue

        m_head = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if m_head:
            flush_table()
            lvl = len(m_head.group(1))
            title = m_head.group(2).strip()
            if lvl == 1 and len(sections) == 0 and current and not current["blocks"]:
                continue
            ensure_section(title, lvl)
            continue

        if stripped.startswith("|") and "|" in stripped[1:]:
            table_lines.append(stripped)
            continue
        flush_table()

        if not stripped or stripped == "---":
            continue

        if stripped.startswith(("- ", "* ")):
            item = stripped[2:].strip()
            if current is not None:
                btype = "trap" if current["tag"] == "trap" else "bullet"
                current["blocks"].append({"type": btype, "content": item})
            continue

        m_num = NUMBERED_ITEM_RE.match(stripped)
        if m_num and current is not None:
            btype = "trap" if current["tag"] == "trap" else ("example" if current["tag"] == "example" else "bullet")
            current["blocks"].append({"type": btype, "content": m_num.group(1).strip()})
            continue

        if stripped.startswith(">"):
            if current is not None:
                current["blocks"].append({"type": "quote", "content": stripped.lstrip("> ").strip()})
            continue

        if current is not None:
            current["blocks"].append({"type": "prose", "content": stripped})

    flush_table()
    if current and current["blocks"]:
        sections.append(current)

    return [s for s in sections if not is_skip_section(s["title"], for_cards=False)]


def trim_answer(text: str, max_len: int = 280) -> str:
    t = clean_md(text)
    if len(t) <= max_len:
        return t
    cut = t.rfind(". ", 0, max_len)
    if cut >= 80:
        return t[: cut + 1]
    return t[: max_len - 1].rstrip() + "…"


@dataclass
class CardBuilder:
    seen_hashes: set[str] = field(default_factory=set)
    cards: list[dict[str, Any]] = field(default_factory=list)
    duplicates_dropped: int = 0
    rejected_quality: int = 0

    def add(
        self,
        *,
        subject_id: str,
        source_file: str,
        section: str,
        card_type: str,
        variant: str,
        front: str,
        back: str,
        tags: list[str] | None = None,
        difficulty: str = "medium",
    ) -> bool:
        f = clean_md(front)
        b = clean_md(back)
        if len(f) < 10 or len(b) < 2 or f.lower() == b.lower():
            self.rejected_quality += 1
            return False
        low_f = f.lower()
        if any(bad in low_f for bad in BAD_FRONT_SUBSTRINGS):
            self.rejected_quality += 1
            return False
        if b.strip("* ").lower() in ("weight", "note", "key point", "example", "tip"):
            self.rejected_quality += 1
            return False
        if PATH_LEAK_RE.search(f) or PATH_LEAK_RE.search(b):
            self.rejected_quality += 1
            return False
        h = norm_hash(subject_id, card_type, f, b)
        if h in self.seen_hashes:
            self.duplicates_dropped += 1
            return False
        self.seen_hashes.add(h)
        meta = SUBJECT_META[subject_id]
        card_tags = sorted(set((tags or []) + [meta["code"], card_type]))
        if meta["status_2027"] in ("REVISED", "REWORDED"):
            if any(k in (section + " " + f + " " + b).lower() for k in (
                "quine", "lu ", "lu decomposition", "socket", "nat", "cidr", "dns", "http",
                "secondary storage", "control unit", "tabular", "fragmentation", "distance vector", "link state"
            )):
                card_tags.append("2027-delta")
        self.cards.append(
            {
                "id": f"{meta['code'].lower()}-{h[:10]}",
                "subject_id": subject_id,
                "subject_code": meta["code"],
                "source_file": source_file,
                "section": strip_section_num(section),
                "card_type": card_type,
                "variant": variant,
                "difficulty": difficulty,
                "tags": card_tags,
                "front": f,
                "back": b,
                "source_excerpt": trim_answer(f"{f} -> {b}", 240),
                "hash": h,
            }
        )
        return True


def make_equation_card(content: str) -> tuple[str, str] | None:
    """Turn 'Label: LHS = RHS' or 'Property = formula' into a crisp formula Q&A card."""
    m = re.match(r"^(?:\*\*)?([^:*\\]{3,50})(?:\*\*)?\s*:\s*(\\\([^\\]{2,90}\\\))(?:\s|$|\.|,|\()", content)
    if m:
        label, expr = m.group(1).strip(), m.group(2).strip()
        if not is_bad_term(label) and ("=" in expr or "\\le" in expr or "\\ge" in expr or "O(" in expr or "\\Theta" in expr):
            return f"What is the formula / bound for **{label}**?", expr
    # Match inline 'name = \(formula\)'
    m2 = re.search(r"([A-Za-z][A-Za-z0-9\-\s'/]{2,40})\s*(?:is|equals|=)\s*(\\\([^\\]{2,80}\\\))", content)
    if m2:
        label, expr = m2.group(1).strip(), m2.group(2).strip()
        if not is_bad_term(label) and len(label.split()) <= 5:
            return f"What is **{label}**?", expr
    return None


def make_cloze(sentence: str) -> tuple[str, str] | None:
    """Create a genuine fill-in-the-blank card over a formula or key numeric bound."""
    s = trim_answer(sentence, 220)
    # Prefer concise inline math on the RHS of an equation or standalone complexity/bound
    m_eq = re.search(r"=\s*([^,;.$]{1,36}?)(?=\\\)|[,;.\s]|$)", s)
    if m_eq and "\\(" in s:
        # Blank out the entire math expr only if short and self-contained
        m_math = re.search(r"\\\(([^\\]{2,36})\\\)", s)
        if m_math and "=" in m_math.group(1):
            lhs, rhs = m_math.group(1).split("=", 1)
            lhs, rhs = lhs.strip(), rhs.strip()
            if 1 <= len(lhs) <= 22 and 1 <= len(rhs) <= 32:
                masked = s.replace(m_math.group(0), f"\\({lhs} = \\text{{?}}\\)", 1)
                return masked, f"\\({rhs}\\)"
    m_num = CLOZE_NUM_RE.search(s)
    if m_num:
        target = m_num.group(1)
        masked = s.replace(target, "______", 1)
        if len(masked) >= 24 and masked != s:
            return masked, f"**{target}**"
    return None


def make_trap_question(trap: str, subject_short: str) -> str:
    """Turn a trap statement into an active-recall prompt without giving away the answer."""
    clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", trap).strip()
    # If statement has a clear subject before ':' or 'vs' or 'is'
    m_col = re.match(r"^([^:]{4,55}):\s+.+$", clean)
    if m_col:
        return f"GATE Trap ({subject_short}): What is the exact rule for **{m_col.group(1).strip()}**?"
    if " vs " in clean.lower():
        topic = clean.split(".")[0][:65].strip()
        return f"GATE Trap ({subject_short}): What is the distinction here — {topic}?"
    if "not" in clean.lower():
        # Ask user to verify the common misconception
        head = clean.split(".")[0]
        if len(head) <= 95:
            return f"True or False ({subject_short})? Explain: “{head}”"
    return f"GATE Trap ({subject_short}): Identify the mistake to avoid for “{clean.split()[0]} {' '.join(clean.split()[1:4])}…”"


def extract_cards_for_subject(
    subject_id: str, source_file: str, sections: list[dict[str, Any]], builder: CardBuilder
) -> None:
    sub_short = SUBJECT_META[subject_id]["short_title"]
    for sec in sections:
        sec_title = sec["title"]
        if is_skip_section(sec_title, for_cards=True):
            continue
        sec_clean = strip_section_num(sec_title)

        for block in sec["blocks"]:
            btype = block["type"]

            if btype == "formula":
                expr = block["content"].strip()
                if len(expr) >= 4:
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="formula",
                        variant="direct",
                        front=f"Write the key equation for **{sec_clean}** ({sub_short}).",
                        back=f"\\[{expr}\\]",
                        difficulty="hard",
                    )

            elif btype == "table":
                headers = block["headers"]
                rows = block["rows"]
                if len(headers) < 2 or is_truth_table(headers, rows):
                    continue
                is_formula_tbl = any(k in sec_title.lower() for k in ("formula", "count", "complexity", "rapid-fire"))
                for row in rows:
                    if len(row) < 2:
                        continue
                    key = row[0].strip()
                    if not key or key.startswith("---") or len(key) < 2:
                        continue
                    clean_key = re.sub(r"\*\*([^*]+)\*\*", r"\1", key).strip()
                    if len(headers) == 2:
                        col1 = headers[1].strip() or "Value"
                        val = row[1].strip()
                        if not val or val == "-":
                            continue
                        q = (
                            f"What is the formula for **{clean_key}**?"
                            if is_formula_tbl
                            else f"({sec_clean}) What is **{col1}** for **{clean_key}**?"
                        )
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="formula" if is_formula_tbl else "table",
                            variant="direct",
                            front=q,
                            back=val,
                            tags=["formula-table"] if is_formula_tbl else ["table-qa"],
                            difficulty="medium",
                        )
                        # Reverse card for concise formula / mapping tables
                        if is_formula_tbl and 2 <= len(val) <= 60 and val.lower() not in ("yes", "no", "true", "false"):
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="formula",
                                variant="reverse",
                                front=f"Which quantity in **{sub_short}** matches: {val}?",
                                back=f"**{clean_key}**",
                                tags=["reverse-formula"],
                                difficulty="medium",
                            )
                    else:
                        # Ask one crisp question per meaningful column (skip blank / "n/a")
                        for i in range(1, min(len(headers), len(row))):
                            col_name = headers[i].strip()
                            cell = row[i].strip()
                            if not col_name or not cell or cell.lower() in ("n/a", "-", "—", ""):
                                continue
                            if len(cell) > 160:
                                cell = trim_answer(cell, 160)
                            is_math_cell = "\\(" in cell or "O(" in cell or "\\Theta" in cell
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="formula" if is_math_cell else "table",
                                variant="direct",
                                front=f"({sec_clean}) For **{clean_key}**, what is **{col_name}**?",
                                back=cell,
                                tags=["comparison"],
                                difficulty="easy" if len(cell) <= 25 else "medium",
                            )

            elif btype == "trap":
                content = block["content"].strip()
                if len(content) < 18:
                    continue
                q = make_trap_question(content, sub_short)
                builder.add(
                    subject_id=subject_id,
                    source_file=source_file,
                    section=sec_title,
                    card_type="trap",
                    variant="direct",
                    front=q,
                    back=trim_answer(content, 280),
                    tags=["trap"],
                    difficulty="hard",
                )

            elif btype == "example":
                content = block["content"].strip()
                if "?" in content:
                    q_part, a_part = content.split("?", 1)
                    q_clean = re.sub(r"^\*\*([^*]+)\*\*\.\s*", r"[\1] ", q_part.strip())
                    if len(q_clean) >= 14 and len(a_part.strip()) >= 2:
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="example",
                            variant="direct",
                            front=f"Practice ({sub_short}): {q_clean}?",
                            back=trim_answer(a_part.strip(), 280),
                            tags=["practice"],
                            difficulty="hard",
                        )
                        continue
                m_ex = BOLD_DEF_RE.match(content)
                if m_ex:
                    label, body = m_ex.group(1).strip().rstrip("."), m_ex.group(2).strip()
                    if ":" in body:
                        q_part, a_part = body.split(":", 1)
                        if 12 <= len(q_part.strip()) <= 160 and len(a_part.strip()) >= 2:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="example",
                                variant="direct",
                                front=f"Practice ({label}): {q_part.strip()}?",
                                back=trim_answer(a_part.strip(), 280),
                                tags=["practice"],
                                difficulty="hard",
                            )

            elif btype in ("bullet", "prose"):
                content = block["content"].strip()
                if len(content) < 18:
                    continue

                # 1) Real "**Term:** definition" cards (strictly filtered)
                m_def = BOLD_DEF_RE.match(content)
                if m_def:
                    term = m_def.group(1).strip().rstrip(":.")
                    defn = m_def.group(2).strip()
                    if not is_bad_term(term) and len(defn) >= 10:
                        short_defn = trim_answer(defn, 260)
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="concept",
                            variant="direct",
                            front=f"({sub_short} · {sec_clean}) What is **{term}**?",
                            back=short_defn,
                            difficulty="medium",
                        )
                        # Reverse card: ONLY if definition is short & specific enough to unambiguously identify the term
                        if 22 <= len(short_defn) <= 150 and len(term.split()) <= 4 and not any(
                            ch in term for ch in ("?", "/", ",")
                        ):
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="concept",
                                variant="reverse",
                                front=f"Which {sub_short} concept matches this definition?\n\n{short_defn}",
                                back=f"**{term}**",
                                tags=["reverse-term"],
                                difficulty="medium",
                            )
                        cl = make_cloze(short_defn)
                        if cl:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="cloze",
                                variant="cloze",
                                front=f"Fill in the blank ({term}): {cl[0]}",
                                back=cl[1],
                                tags=["cloze"],
                                difficulty="easy",
                            )
                    continue

                # 2) Crisp formula/equation Q&A from inline math
                eq = make_equation_card(content)
                if eq:
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="formula",
                        variant="direct",
                        front=f"({sub_short} · {sec_clean}) {eq[0]}",
                        back=eq[1],
                        difficulty="medium",
                    )
                    continue

                # 3) Cloze deletion over a numeric bound or equation
                cl = make_cloze(content)
                if cl:
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="cloze",
                        variant="cloze",
                        front=f"Fill in the blank ({sub_short} · {sec_clean}): {cl[0]}",
                        back=cl[1],
                        tags=["cloze"],
                        difficulty="easy",
                    )


def parse_sprint_days() -> list[dict[str, Any]]:
    if not SPRINT_FILE.exists():
        return []
    days: list[dict[str, Any]] = []
    phase = "Phase 1"
    for line in SPRINT_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("### Phase"):
            phase = s[4:].strip()
            continue
        if re.match(r"^\|\s*\*\*D\d+\*\*\s*\|", s):
            cols = split_table_row(s)
            if len(cols) >= 4:
                day_id = re.sub(r"[*]", "", cols[0]).strip()
                focus = cols[2].strip()
                linked = [sid for sid in SUBJECT_META if f"{sid}.md" in focus]
                days.append(
                    {
                        "id": day_id,
                        "day_number": int(re.sub(r"\D", "", day_id) or "0"),
                        "phase": phase,
                        "date": cols[1].strip(),
                        "focus": focus,
                        "checkpoint": cols[3].strip(),
                        "subjects": linked,
                    }
                )
    return days


def parse_syllabus() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if SYLLABUS_FILE.exists():
        cur_sec = "General"
        for line in SYLLABUS_FILE.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            m_sec = re.match(r"^###?\s+(?:Section\s+\d+:?\s*)?(.+)$", s)
            if m_sec:
                cur_sec = m_sec.group(1).strip()
                continue
            if s.startswith(("- ", "* ")) and len(s) > 6:
                items.append({"section": cur_sec, "text": s[2:].strip()})
    return items


def compile_all(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    (out_dir / "notes").mkdir(parents=True, exist_ok=True)
    (out_dir / "cards").mkdir(parents=True, exist_ok=True)

    builder = CardBuilder()
    subjects_manifest: list[dict[str, Any]] = []
    type_totals: dict[str, int] = {}

    for path in sorted(NOTES_DIR.glob("[0-9][0-9]_*.md")):
        sid = path.stem
        if sid not in SUBJECT_META:
            continue
        meta = SUBJECT_META[sid]
        sections = parse_note_sections(path.read_text(encoding="utf-8"), sid)
        before_count = len(builder.cards)
        extract_cards_for_subject(sid, path.name, sections, builder)
        subject_cards = builder.cards[before_count:]

        (out_dir / "notes" / f"{sid}.json").write_text(
            json.dumps(
                {
                    "id": sid, **meta, "source_file": path.name,
                    "section_count": len(sections), "card_count": len(subject_cards), "sections": sections,
                },
                ensure_ascii=False, separators=(",", ":"),
            ),
            encoding="utf-8",
        )
        (out_dir / "cards" / f"{sid}.json").write_text(
            json.dumps(subject_cards, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )

        per_type: dict[str, int] = {}
        for c in subject_cards:
            ct = c["card_type"]
            per_type[ct] = per_type.get(ct, 0) + 1
            type_totals[ct] = type_totals.get(ct, 0) + 1

        subjects_manifest.append(
            {
                "id": sid, **meta, "source_file": path.name,
                "section_count": len(sections), "card_count": len(subject_cards),
                "cards_by_type": per_type,
                "formula_count": sum(
                    1 for s in sections for b in s["blocks"]
                    if b["type"] == "formula" or (b["type"] in ("bullet", "prose") and MATH_RE.search(b["content"]))
                ),
                "trap_count": sum(1 for s in sections for b in s["blocks"] if b["type"] == "trap"),
            }
        )

    sprint_days = parse_sprint_days()
    syllabus_items = parse_syllabus()
    manifest = {
        "app": "GATE 2027 CS Study Studio",
        "exam_date": "2027-02-06",
        "total_subjects": len(subjects_manifest),
        "total_cards": len(builder.cards),
        "cards_by_type": type_totals,
        "duplicates_dropped": builder.duplicates_dropped,
        "rejected_quality": builder.rejected_quality,
        "sprint_days": len(sprint_days),
        "subjects": subjects_manifest,
        "data_integrity": {
            "source_grounded": True,
            "fabricated_pyqs": 0,
            "note": "High-signal active-recall Q&A cards compiled deterministically from GATE_2027/SUBJECT_NOTES/.",
        },
    }

    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "sprint.json").write_text(json.dumps(sprint_days, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "syllabus.json").write_text(
        json.dumps({"items": syllabus_items, "subjects": subjects_manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "compiler_report.json").write_text(
        json.dumps(
            {
                "total_cards": len(builder.cards),
                "cards_by_type": type_totals,
                "duplicates_dropped": builder.duplicates_dropped,
                "rejected_quality": builder.rejected_quality,
                "per_subject": {s["id"]: s["card_count"] for s in subjects_manifest},
            },
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile high-signal GATE 2027 CS flashcards.")
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    m = compile_all(args.out)
    print(f"Compiled {m['total_subjects']} subjects -> {m['total_cards']} clean Q&A flashcards")
    print(f"By type: {m['cards_by_type']}")
    print(f"Duplicates dropped: {m['duplicates_dropped']} | Rejected low-signal: {m['rejected_quality']}")
    for s in m["subjects"]:
        print(f"  {s['id']}: {s['card_count']} cards ({s['cards_by_type']})")


if __name__ == "__main__":
    main()
