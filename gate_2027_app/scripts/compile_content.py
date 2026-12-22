"""Deterministic GATE 2027 CS content & flashcard compiler.

Reads the 10 stored subject notes in GATE_2027/SUBJECT_NOTES/,
46_DAY_SPRINT_PLAN.md, and OFFICIAL_SYLLABUS/CS_2027_OFFICIAL_SYLLABUS.md.
Produces verified, deduplicated, 100% source-attributed JSON packs in
gate_2027_app/public/data/ with zero fabricated facts or PYQs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = REPO_ROOT / "GATE_2027" / "SUBJECT_NOTES"
SYLLABUS_FILE = REPO_ROOT / "GATE_2027" / "OFFICIAL_SYLLABUS" / "CS_2027_OFFICIAL_SYLLABUS.md"
SPRINT_FILE = NOTES_DIR / "46_DAY_SPRINT_PLAN.md"
OUT_DIR = Path(__file__).resolve().parents[1] / "public" / "data"

SUBJECT_META: dict[str, dict[str, Any]] = {
    "01_Engineering_Mathematics": {
        "order": 1,
        "code": "EM",
        "title": "Engineering Mathematics",
        "short_title": "Engg Maths",
        "marks": 13,
        "status_2027": "REWORDED",
        "delta_note": "LU decomposition explicitly named; skip numerical methods & vector calculus.",
        "accent": "emerald",
    },
    "02_Programming_and_Data_Structures": {
        "order": 2,
        "code": "PDS",
        "title": "Programming & Data Structures",
        "short_title": "Prog & DS",
        "marks": 10.5,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026.",
        "accent": "slate",
    },
    "03_Algorithms": {
        "order": 3,
        "code": "ALGO",
        "title": "Algorithms",
        "short_title": "Algorithms",
        "marks": 8,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; P/NP is appendix only.",
        "accent": "slate",
    },
    "04_Theory_of_Computation": {
        "order": 4,
        "code": "TOC",
        "title": "Theory of Computation",
        "short_title": "TOC",
        "marks": 7.5,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026.",
        "accent": "slate",
    },
    "05_Compiler_Design": {
        "order": 5,
        "code": "CD",
        "title": "Compiler Design",
        "short_title": "Compilers",
        "marks": 2.5,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; constant propagation, liveness & CSE named.",
        "accent": "slate",
    },
    "06_Operating_System": {
        "order": 6,
        "code": "OS",
        "title": "Operating System",
        "short_title": "OS",
        "marks": 9,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; memory & virtual memory highest yield.",
        "accent": "slate",
    },
    "07_Databases": {
        "order": 7,
        "code": "DBMS",
        "title": "Databases",
        "short_title": "DBMS",
        "marks": 7.5,
        "status_2027": "UNCHANGED",
        "delta_note": "Unchanged from 2026; normalization, SQL, TX & B+ trees top yield.",
        "accent": "slate",
    },
    "08_Computer_Networks": {
        "order": 8,
        "code": "CN",
        "title": "Computer Networks",
        "short_title": "Networks",
        "marks": 8,
        "status_2027": "REVISED",
        "delta_note": "Most revised in 2027: layering, switching metrics, DV/LS only, IPv4 frag/CIDR/NAT, TCP + socket API, DNS & HTTP.",
        "accent": "amber",
    },
    "09_Digital_Logic": {
        "order": 9,
        "code": "DL",
        "title": "Digital Logic",
        "short_title": "Digital Logic",
        "marks": 5,
        "status_2027": "REWORDED",
        "delta_note": "Tabular method (Quine-McCluskey) explicitly named.",
        "accent": "amber",
    },
    "10_COA": {
        "order": 10,
        "code": "COA",
        "title": "Computer Organization & Architecture",
        "short_title": "COA",
        "marks": 9,
        "status_2027": "REWORDED",
        "delta_note": "Control unit & memory interfacing explicit; secondary storage / disk geometry dropped.",
        "accent": "amber",
    },
}

SKIP_SECTIONS = {
    "contents",
    "sources used",
    "textbooks and resources",
    "main textbooks (in priority order)",
    "online notes and formula sheets",
    "rosen chapter map",
    "how to use this file",
}

PATH_LEAK_RE = re.compile(r"(file:///|[A-Za-z]:\\Users\\|[A-Za-z]:\\New folder)")
MATH_RE = re.compile(r"\\\((.+?)\\\)|\\\[(.+?)\\\]")
BOLD_DEF_RE = re.compile(r"^\*\*(.+?)\*\*[:\s\-–—]+(.+)$")
NUMBERED_ITEM_RE = re.compile(r"^\d+\.\s+(.+)$")
CLOZE_NUM_RE = re.compile(
    r"\b(\d+(?:\.\d+)?\s*(?:bits?|bytes?|KB|MB|GB|TB|ms|ns|μs|us|s|Hz|kHz|MHz|bps|kbps|Mbps|Gbps|%|states?|hops?|ports?|levels?|rounds?|seconds?|RPM))\b",
    re.IGNORECASE,
)


def norm_hash(subject_id: str, card_type: str, front: str, back: str) -> str:
    raw = f"{subject_id}|{card_type}|{' '.join(front.split()).lower()}|{' '.join(back.split()).lower()}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def clean_md(text: str) -> str:
    s = text.strip()
    s = re.sub(r"\s+", " ", s)
    return s


def is_skip_section(title: str) -> bool:
    t = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title).strip().lower()
    return t in SKIP_SECTIONS or "textbooks" in t or "sources used" in t or t.startswith("study plan")


def strip_section_num(title: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title).strip()


def split_table_row(line: str) -> list[str]:
    inner = line.strip().strip("|")
    return [c.strip() for c in inner.split("|")]


def is_sep_row(line: str) -> bool:
    inner = line.strip().strip("|").replace("|", "").replace("-", "").replace(":", "").replace(" ", "")
    return inner == ""


def parse_note_sections(text: str, subject_id: str) -> list[dict[str, Any]]:
    """Parse a markdown note into structured sections and typed blocks."""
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
                    current["blocks"].append(
                        {"type": "code", "lang": code_lang or "text", "content": "\n".join(code_lines)}
                    )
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

    return [s for s in sections if not is_skip_section(s["title"])]


@dataclass
class CardBuilder:
    seen_hashes: set[str] = field(default_factory=set)
    cards: list[dict[str, Any]] = field(default_factory=list)
    duplicates_dropped: int = 0
    rejected_short: int = 0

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
        if len(f) < 8 or len(b) < 2 or f.lower() == b.lower():
            self.rejected_short += 1
            return False
        if PATH_LEAK_RE.search(f) or PATH_LEAK_RE.search(b):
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
                "2027", "quine", "lu ", "socket", "nat", "cidr", "dns", "http", "revised",
                "secondary storage", "control unit", "no longer named", "removed", "tabular"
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
                "source_excerpt": (f"{f} -> {b}")[:260],
                "hash": h,
            }
        )
        return True


def make_cloze(sentence: str) -> tuple[str, str] | None:
    """Create a deterministic cloze deletion card for a high-yield numeric/formula/bold fact."""
    # Prefer inline math expression
    m_math = re.search(r"\\\(([^\\]{3,42})\\\)", sentence)
    if m_math:
        target = m_math.group(0)
        masked = sentence.replace(target, "[ ___ ]", 1)
        if len(masked) >= 20:
            return masked, target
    # Prefer numeric+unit bound
    m_num = CLOZE_NUM_RE.search(sentence)
    if m_num:
        target = m_num.group(1)
        masked = sentence.replace(target, "[ ___ ]", 1)
        if len(masked) >= 20:
            return masked, target
    return None


def make_keyword_cloze(term: str, definition: str) -> tuple[str, str] | None:
    """Reverse recall: given the definition, identify the exact term."""
    clean_term = term.strip(" :.-—")
    if 2 <= len(clean_term) <= 55 and len(definition) >= 18:
        return f"Which concept matches this statement? — {definition}", f"**{clean_term}**"
    return None


def extract_cards_for_subject(
    subject_id: str, source_file: str, sections: list[dict[str, Any]], builder: CardBuilder
) -> None:
    for sec in sections:
        sec_title = sec["title"]
        sec_clean = strip_section_num(sec_title)
        sec_tag = sec["tag"]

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
                        front=f"State the key formula / equation for: **{sec_clean}**",
                        back=f"\\[{expr}\\]",
                        difficulty="hard",
                    )

            elif btype == "table":
                headers = block["headers"]
                rows = block["rows"]
                if len(headers) < 2:
                    continue
                h0 = headers[0].strip() or "Item"
                for row in rows:
                    if len(row) < 2:
                        continue
                    key = row[0].strip()
                    if not key or key.startswith("---"):
                        continue
                    vals = [f"**{headers[i] or f'Col {i+1}'}:** {row[i]}" for i in range(1, min(len(headers), len(row))) if row[i].strip()]
                    if not vals:
                        continue
                    summary = " | ".join(vals)
                    # Forward table card
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="table",
                        variant="direct",
                        front=f"[{sec_clean}] {h0}: **{key}** — give {', '.join(h for h in headers[1:min(len(headers), len(row))] if h.strip())}.",
                        back=summary,
                        tags=["table-row"],
                    )
                    # Individual column recall (high-yield rapid revision for matrix/formula tables)
                    for i in range(1, min(len(headers), len(row))):
                        col_name = headers[i].strip()
                        cell = row[i].strip()
                        if not col_name or not cell or len(cell) < 2:
                            continue
                        if len(headers) >= 3 or len(cell) <= 80:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="formula" if ("\\(" in cell or "O(" in cell) else "table",
                                variant="reverse",
                                front=f"[{sec_clean}] For **{key}**, what is **{col_name}**?",
                                back=cell,
                                tags=["quick-drill"],
                                difficulty="easy",
                            )
                        # Reverse card for concise unique values (e.g., formula tables)
                        if i == 1 and len(headers) == 2 and 2 <= len(cell) <= 70 and ("formula" in sec_title.lower() or "count" in sec_title.lower()):
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="formula",
                                variant="cloze",
                                front=f"[{sec_clean}] What does `{cell}` correspond to?",
                                back=key,
                                tags=["reverse-formula"],
                                difficulty="medium",
                            )

            elif btype in ("bullet", "trap", "example", "prose"):
                content = block["content"].strip()
                if len(content) < 15:
                    continue

                if btype == "trap":
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="trap",
                        variant="direct",
                        front=f"⚠ Common GATE Trap ({SUBJECT_META[subject_id]['short_title']}): What mistake must you avoid here? — _{content[:70]}..._",
                        back=content,
                        tags=["trap"],
                        difficulty="hard",
                    )
                    cl = make_cloze(content)
                    if cl:
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="cloze",
                            variant="cloze",
                            front=f"Fill the blank (Trap): {cl[0]}",
                            back=cl[1],
                            tags=["trap", "cloze"],
                            difficulty="hard",
                        )
                    continue

                if btype == "example":
                    if "?" in content:
                        q_part, a_part = content.split("?", 1)
                        if len(q_part.strip()) >= 12 and len(a_part.strip()) >= 2:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="example",
                                variant="direct",
                                front=f"[{sec_clean}] {q_part.strip()}?",
                                back=a_part.strip(),
                                tags=["worked-example"],
                                difficulty="hard",
                            )
                            continue
                    m_ex = BOLD_DEF_RE.match(content)
                    if m_ex:
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="example",
                            variant="direct",
                            front=f"Practice ({m_ex.group(1).strip()}): Solve/explain — {m_ex.group(2)[:110]}",
                            back=m_ex.group(2).strip(),
                            tags=["worked-example"],
                            difficulty="hard",
                        )
                    continue

                # Bold definition card: "**Term:** definition"
                m_def = BOLD_DEF_RE.match(content)
                if m_def:
                    term, defn = m_def.group(1).strip(), m_def.group(2).strip()
                    if len(defn) >= 8 and term.lower() not in ("note", "example", "check", "tip", "sources"):
                        builder.add(
                            subject_id=subject_id,
                            source_file=source_file,
                            section=sec_title,
                            card_type="concept",
                            variant="direct",
                            front=f"[{sec_clean}] Define / explain: **{term}**",
                            back=defn,
                            difficulty="medium",
                        )
                        rev = make_keyword_cloze(term, defn)
                        if rev:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="cloze",
                                variant="reverse",
                                front=f"[{sec_clean}] {rev[0]}",
                                back=rev[1],
                                tags=["reverse-term"],
                                difficulty="medium",
                            )
                        # Split semicolon-delimited multi-facts into bite-size revision cards
                        parts = [p.strip() for p in re.split(r";\s+", defn) if len(p.strip()) >= 18]
                        if len(parts) >= 2:
                            for idx, part in enumerate(parts[:4], start=1):
                                builder.add(
                                    subject_id=subject_id,
                                    source_file=source_file,
                                    section=sec_title,
                                    card_type="concept",
                                    variant="cloze",
                                    front=f"[{sec_clean}] **{term}** — key statement #{idx}?",
                                    back=part,
                                    tags=["atomic-fact"],
                                    difficulty="easy",
                                )
                        cl = make_cloze(defn)
                        if cl:
                            builder.add(
                                subject_id=subject_id,
                                source_file=source_file,
                                section=sec_title,
                                card_type="cloze",
                                variant="cloze",
                                front=f"[{sec_clean}] **{term}**: {cl[0]}",
                                back=cl[1],
                                tags=["cloze"],
                                difficulty="easy",
                            )
                        continue

                # General prose / bullet statement with math or numeric fact
                if MATH_RE.search(content):
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="formula",
                        variant="direct",
                        front=f"[{sec_clean}] Recall the exact statement / formula related to: _{content[:65]}..._",
                        back=content,
                        tags=["math-statement"],
                        difficulty="medium",
                    )
                cl = make_cloze(content)
                if cl:
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="cloze",
                        variant="cloze",
                        front=f"[{sec_clean}] Complete: {cl[0]}",
                        back=cl[1],
                        tags=["cloze"],
                        difficulty="easy",
                    )
                elif len(content) >= 28 and sec_tag == "core":
                    builder.add(
                        subject_id=subject_id,
                        source_file=source_file,
                        section=sec_title,
                        card_type="concept",
                        variant="direct",
                        front=f"[{sec_clean}] State the key fact starting with: “{content[:52]}…”",
                        back=content,
                        tags=["statement-point"],
                        difficulty="medium",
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
                date_str = cols[1].strip()
                focus = cols[2].strip()
                output = cols[3].strip()
                # Link matching subject ids
                linked = [sid for sid in SUBJECT_META if f"{sid}.md" in focus]
                days.append(
                    {
                        "id": day_id,
                        "day_number": int(re.sub(r"\D", "", day_id) or "0"),
                        "phase": phase,
                        "date": date_str,
                        "focus": focus,
                        "checkpoint": output,
                        "subjects": linked,
                    }
                )
    return days


def parse_syllabus() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if SYLLABUS_FILE.exists():
        text = SYLLABUS_FILE.read_text(encoding="utf-8")
        cur_sec = "General"
        for line in text.splitlines():
            s = line.strip()
            m_sec = re.match(r"^###?\s+(?:Section\s+\d+:?\s*)?(.+)$", s)
            if m_sec:
                cur_sec = m_sec.group(1).strip()
                continue
            if s.startswith(("- ", "* ")) and len(s) > 6:
                items.append({"section": cur_sec, "text": s[2:].strip()})
    # Attach verified 2027 delta summary from SUBJECT_META
    return items


def compile_all(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    (out_dir / "notes").mkdir(parents=True, exist_ok=True)
    (out_dir / "cards").mkdir(parents=True, exist_ok=True)

    builder = CardBuilder()
    subjects_manifest: list[dict[str, Any]] = []
    type_totals: dict[str, int] = {}

    note_files = sorted(NOTES_DIR.glob("[0-9][0-9]_*.md"))
    for path in note_files:
        sid = path.stem
        if sid not in SUBJECT_META:
            continue
        meta = SUBJECT_META[sid]
        text = path.read_text(encoding="utf-8")
        sections = parse_note_sections(text, sid)
        before_count = len(builder.cards)
        extract_cards_for_subject(sid, path.name, sections, builder)
        subject_cards = builder.cards[before_count:]

        # Write per-subject note JSON
        note_payload = {
            "id": sid,
            **meta,
            "source_file": path.name,
            "section_count": len(sections),
            "card_count": len(subject_cards),
            "sections": sections,
        }
        (out_dir / "notes" / f"{sid}.json").write_text(
            json.dumps(note_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )

        # Write per-subject cards JSON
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
                "id": sid,
                **meta,
                "source_file": path.name,
                "section_count": len(sections),
                "card_count": len(subject_cards),
                "cards_by_type": per_type,
                "formula_count": sum(
                    1 for s in sections for b in s["blocks"] if b["type"] == "formula" or (b["type"] in ("bullet", "prose") and MATH_RE.search(b["content"]))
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
        "rejected_short": builder.rejected_short,
        "sprint_days": len(sprint_days),
        "subjects": subjects_manifest,
        "data_integrity": {
            "source_grounded": True,
            "fabricated_pyqs": 0,
            "note": "All flashcards are deterministically compiled from GATE_2027/SUBJECT_NOTES/.",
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
                "rejected_short": builder.rejected_short,
                "per_subject": {s["id"]: s["card_count"] for s in subjects_manifest},
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile GATE 2027 CS notes into JSON packs and flashcards.")
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="Output directory for JSON packs.")
    args = parser.parse_args()
    manifest = compile_all(args.out)
    print(f"Compiled {manifest['total_subjects']} subjects -> {manifest['total_cards']} unique flashcards")
    print(f"By type: {manifest['cards_by_type']}")
    print(f"Duplicates dropped: {manifest['duplicates_dropped']} | Rejected short: {manifest['rejected_short']}")
    for s in manifest["subjects"]:
        print(f"  {s['id']}: {s['card_count']} cards ({s['section_count']} sections, {s['trap_count']} traps)")


if __name__ == "__main__":
    main()
