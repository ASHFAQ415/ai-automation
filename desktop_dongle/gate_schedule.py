"""GATE 2027 CS — 72-Day Daily Schedule Engine for FALTU Companion.

Returns today's structured study schedule with timestamped blocks,
progress tracking, and F.A.L.T.U. companion-ready messages.

Plan: Mohd Ashfaq · Start: 26 Nov 2026 · Target: GATE 2027 CS (IIT Hyderabad)
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

# ─── Constants ────────────────────────────────────────────────────────────────
PLAN_START = date(2026, 11, 26)   # Day 1
EXAM_DATE  = date(2027, 2, 6)     # Earliest target date

HERE = Path(__file__).resolve().parent
PROGRESS_FILE = HERE / ".gate_progress.json"

# ─── Phase 1 weekly subjects (26 Nov – 13 Jan, 7 weeks) ──────────────────────
# Format: (week_num, date_start, date_end, subjects, topics)
PHASE1_WEEKS = [
    (1,  date(2026, 11, 26), date(2026, 12,  2),
     "Discrete Maths + Probability",
     "Logic, sets/relations/lattices, groups, graph theory, counting, recurrences; Bayes, distributions"),
    (2,  date(2026, 12,  3), date(2026, 12,  9),
     "Linear Algebra, Calculus, Digital Logic",
     "Eigenvalues, LU decomp, rank; limits, maxima, integration; K-maps, sequential circuits, IEEE 754"),
    (3,  date(2026, 12, 10), date(2026, 12, 16),
     "COA + Programming",
     "Addressing modes, pipelining hazards, cache mapping, DMA; C pointers, recursion, output-tracing"),
    (4,  date(2026, 12, 17), date(2026, 12, 23),
     "Data Structures + Algorithms (Part 1)",
     "Trees, BST, heaps, hashing; asymptotics, Master theorem, sorting, searching"),
    (5,  date(2026, 12, 24), date(2026, 12, 30),
     "Algorithms (Part 2) + Compiler Design",
     "Greedy, DP, D&C, graph traversals, MST, NP-completeness; LL/LR parsing, SDT, intermediate code"),
    (6,  date(2026, 12, 31), date(2027,  1,  6),
     "Theory of Computation + OS (start)",
     "DFA/NFA/regex, CFG/PDA, pumping lemma, decidability; processes, scheduling"),
    (7,  date(2027,  1,  7), date(2027,  1, 13),
     "OS (finish) + DBMS + Networks",
     "Sync/semaphores, deadlock, paging; normal forms, SQL, B-trees; TCP, routing, CIDR, DNS/HTTP"),
]

# Phase 2: Weak-area repair (14 – 20 Jan)
PHASE2_START = date(2027, 1, 14)
PHASE2_END   = date(2027, 1, 20)

# Phase 3: Full mocks (21 Jan – 5 Feb)
PHASE3_MOCKS = [
    (date(2027, 1, 21), "GATE 2026 CS1 — Full Mock"),
    (date(2027, 1, 23), "GATE 2026 CS2 — Full Mock"),
    (date(2027, 1, 25), "GATE 2025 CS1 — Full Mock"),
    (date(2027, 1, 27), "GATE 2025 CS2 — Full Mock"),
    (date(2027, 1, 29), "GATE 2024 CS2 — Full Mock"),
    (date(2027, 1, 31), "GATE 2022 CS — Full Mock"),
    (date(2027, 2,  2), "Re-attempt Worst Paper"),
    (date(2027, 2,  3), "Formula Sheets + Error Log Review Only"),
    (date(2027, 2,  4), "Formula Sheets + Error Log Review Only"),
    (date(2027, 2,  5), "Light Revision · Admit Card Check · Sleep by 10 PM"),
]

# Daily time blocks (weekdays)
WEEKDAY_BLOCKS = [
    ("06:00", "08:30", "📖 Concept Study", "Video / notes + standard textbook for today's subject"),
    ("08:30", "09:15", "🍳 Breakfast Break",  "Rest and breakfast"),
    ("09:15", "12:30", "📝 PYQ Practice",     "Topic-wise Previous Year Questions + error log"),
    ("12:30", "14:30", "🍽️ Lunch & Rest",     "Lunch and rest"),
    ("14:30", "17:30", "📚 Second Subject",   "Second subject block — lighter or revision"),
    ("17:30", "18:30", "🏃 Exercise Break",   "Exercise, walk, or rest"),
    ("18:30", "19:30", "🧠 GA + Notes",       "GA (20 min) + formula/short-notes notebook (40 min)"),
    ("19:30", "20:30", "🍜 Dinner + Jobs",    "Dinner + job search / portfolio (30 min)"),
    ("20:30", "21:30", "🔄 Error Log Review", "Revise today's error log and plan tomorrow"),
]

# Weekend blocks
SATURDAY_BLOCKS = [
    ("09:00", "12:00", "📋 Timed Sectional Test", "3-hour timed sectional/full paper under exam conditions"),
    ("12:00", "13:00", "🍳 Lunch Break",           "Lunch rest"),
    ("13:00", "17:00", "📖 Concept Catch-up",     "Cover any unfinished subjects from the week"),
    ("17:00", "18:00", "🏃 Exercise Break",        "Exercise or walk"),
    ("18:00", "20:00", "✍️ Short Notes",           "Compile one-pagers: formulas, complexities, templates"),
]

SUNDAY_BLOCKS = [
    ("09:00", "11:00", "🔍 Test Analysis",        "Analyse Saturday's test, revisit every wrong answer"),
    ("11:00", "13:00", "📝 Weak Topic Redo",       "Redo all wrong questions without looking at solutions"),
    ("13:00", "14:00", "🍽️ Lunch Break",           "Lunch and rest"),
    ("14:00", "15:00", "📆 Week Review",           "Review the week's topics, update error log summary"),
    ("15:00", "21:00", "🌅 Evening Off",           "Take the evening off — no study. Rest, recharge, job search OK"),
]

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _days_elapsed(today: date | None = None) -> int:
    t = today or date.today()
    delta = (t - PLAN_START).days
    return max(0, delta)

def _days_remaining(today: date | None = None) -> int:
    t = today or date.today()
    return max(0, (EXAM_DATE - t).days)

def _week_for_date(d: date) -> tuple[int, str, str] | None:
    """Return (week_num, subjects, topics) for a Phase 1 date."""
    for wk, ws, we, subj, topics in PHASE1_WEEKS:
        if ws <= d <= we:
            return wk, subj, topics
    return None

def _phase_for_date(d: date) -> str:
    if d < PLAN_START:
        return "pre-start"
    if d <= PHASE1_WEEKS[-1][2]:
        return "phase1"
    if PHASE2_START <= d <= PHASE2_END:
        return "phase2"
    if d <= EXAM_DATE:
        return "phase3"
    if d == EXAM_DATE:
        return "exam"
    return "post-exam"

def _mock_for_date(d: date) -> str | None:
    for mock_date, label in PHASE3_MOCKS:
        if mock_date == d:
            return label
    return None

def _time_to_minutes(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m

def _current_block(blocks: list[tuple], now: datetime | None = None) -> int | None:
    """Return index of the currently active time block, or None."""
    t = now or datetime.now()
    cur = t.hour * 60 + t.minute
    for i, (start, end, *_) in enumerate(blocks):
        s = _time_to_minutes(start)
        e = _time_to_minutes(end)
        if s <= cur < e:
            return i
    return None

# ─── Load / save progress ─────────────────────────────────────────────────────

def load_progress() -> dict[str, Any]:
    if PROGRESS_FILE.exists():
        try:
            return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"completed_days": [], "error_log_count": 0, "subjects_done": [], "notes": {}}

def save_progress(data: dict[str, Any]) -> None:
    try:
        PROGRESS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    except Exception:
        pass

def mark_day_complete(d: date | None = None) -> None:
    today = (d or date.today()).isoformat()
    p = load_progress()
    if today not in p["completed_days"]:
        p["completed_days"].append(today)
        save_progress(p)

# ─── Main public API ──────────────────────────────────────────────────────────

def get_today_schedule(today: date | None = None, now: datetime | None = None) -> dict[str, Any]:
    """Return the full schedule object for today, ready for FALTU companion rendering."""
    t = today or date.today()
    cur = now or datetime.now()
    day_num = _days_elapsed(t) + 1  # Day 1 = 26 Nov
    days_left = _days_remaining(t)
    weekday = t.weekday()  # 0=Mon, 5=Sat, 6=Sun
    phase = _phase_for_date(t)
    progress = load_progress()
    completed_today = t.isoformat() in progress["completed_days"]

    # Determine subjects for today
    week_info = _week_for_date(t)
    today_subject = ""
    today_topics = ""
    week_num = 0
    mock_label = None

    if phase == "phase1" and week_info:
        week_num, today_subject, today_topics = week_info
    elif phase == "phase2":
        today_subject = "Weak Area Repair"
        today_topics = "Rank subjects by error log · Re-solve all wrong Qs · Build formula cheat sheets"
    elif phase == "phase3":
        mock_label = _mock_for_date(t)
        if mock_label:
            today_subject = mock_label
            today_topics = "3-hour timed exam conditions · Same time as your likely paper session"
        else:
            today_subject = "Analysis + Weak Topic Revision"
            today_topics = "Analyse previous mock (2 hrs) · Revise weakest 2–3 topics · GA timed set"
    elif phase == "pre-start":
        today_subject = "Plan not started yet"
        today_topics = "Plan starts 26 Nov 2026"

    # Pick correct time blocks
    if weekday == 5:    # Saturday
        blocks = SATURDAY_BLOCKS
        day_type = "Saturday — Timed Test Day"
    elif weekday == 6:  # Sunday
        blocks = SUNDAY_BLOCKS
        day_type = "Sunday — Analysis & Rest Day"
    else:
        blocks = WEEKDAY_BLOCKS
        day_type = "Weekday Study Day"

    # Build block list with active/past/future status
    active_idx = _current_block(blocks, cur)
    block_list = []
    cur_minutes = cur.hour * 60 + cur.minute
    for i, block in enumerate(blocks):
        start_hm, end_hm, label, detail = block
        s = _time_to_minutes(start_hm)
        e = _time_to_minutes(end_hm)
        if i == active_idx:
            status = "active"
        elif cur_minutes >= e:
            status = "past"
        else:
            status = "upcoming"
        block_list.append({
            "start": start_hm,
            "end": end_hm,
            "label": label,
            "detail": detail,
            "status": status,
        })

    # Motivational message
    if days_left > 50:
        mood = "🔥 Strong start! Foundation phase — go deep on every concept."
    elif days_left > 30:
        mood = "⚡ Mid-game. No new resources. Squeeze every PYQ."
    elif days_left > 14:
        mood = "🎯 Finals zone! Full mocks only. Fix patterns, not topics."
    elif days_left > 0:
        mood = "🚀 Last stretch! Error logs and formula sheets only. Trust your prep."
    else:
        mood = "🏆 Exam day! You've done the work. Focus and go!"

    return {
        "day_num": day_num,
        "days_left": days_left,
        "date": t.isoformat(),
        "weekday": t.strftime("%A"),
        "day_type": day_type,
        "phase": phase,
        "week_num": week_num,
        "subject": today_subject,
        "topics": today_topics,
        "is_mock_day": bool(mock_label),
        "mock_label": mock_label or "",
        "blocks": block_list,
        "completed_today": completed_today,
        "total_completed": len(progress["completed_days"]),
        "error_log_count": progress.get("error_log_count", 0),
        "mood": mood,
        "progress_pct": round(min(100, _days_elapsed(t) / 72 * 100), 1),
    }


def get_schedule_summary(today: date | None = None) -> str:
    """Return short markdown summary suitable for FALTU bubble/chat."""
    s = get_today_schedule(today)
    lines = [
        f"**📅 GATE Day {s['day_num']}/72** · {s['days_left']} days to exam",
        f"**{s['weekday']} — {s['day_type']}**",
        f"",
        f"📚 **Today:** {s['subject']}",
    ]
    if s['topics']:
        lines.append(f"🗂️ Topics: _{s['topics'][:100]}..._" if len(s['topics']) > 100 else f"🗂️ Topics: _{s['topics']}_")
    lines.append("")
    lines.append(s['mood'])
    lines.append(f"⏳ Progress: {s['progress_pct']}% complete")
    return "\n".join(lines)


def _fmt_time_12h(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {suffix}"


def _fmt_duration(mins: int) -> str:
    if mins < 60:
        return f"{mins}m"
    h, m = divmod(mins, 60)
    return f"{h}h {m}m" if m else f"{h}h"


def get_friendly_companion_message(
    now: datetime | None = None,
    name: str = "Ashfaq",
) -> dict[str, Any]:
    """Return friendly, timestamp-aware bubble + chat messages for the Chibi companion."""
    cur = now or datetime.now()
    t = cur.date()
    s = get_today_schedule(today=t, now=cur)
    cur_min = cur.hour * 60 + cur.minute
    time_str = cur.strftime("%I:%M %p").lstrip("0")

    blocks = s["blocks"]
    active_block = next((b for b in blocks if b["status"] == "active"), None)
    next_block = next((b for b in blocks if b["status"] == "upcoming"), None)

    subj = s["subject"] or "GATE 2027 Prep"
    day_tag = f"Day {s['day_num']}/72"

    if cur.hour < 5:
        salutation = f"Still up, {name}? 🌙"
    elif cur.hour < 12:
        salutation = f"Good morning, {name}! ☀️"
    elif cur.hour < 17:
        salutation = f"Hey {name}! 🌤️"
    elif cur.hour < 21:
        salutation = f"Good evening, {name}! ✨"
    else:
        salutation = f"Hey {name}! 🌙"

    if active_block:
        end_min = _time_to_minutes(active_block["end"])
        mins_left = max(1, end_min - cur_min)
        left_str = _fmt_duration(mins_left)
        label = active_block["label"]
        detail = active_block["detail"]
        active_key = f"{t.isoformat()}:active:{active_block['start']}"

        bubble = (
            f"{salutation} ({time_str}) — {label} right now ({left_str} left)! "
            f"{day_tag}: {subj} ♡"
        )
        chat_intro = (
            f"{salutation} It's **{time_str}** (**{day_tag}** · {s['days_left']} days to GATE).\n\n"
            f"📌 **Right now ({_fmt_time_12h(active_block['start'])} – {_fmt_time_12h(active_block['end'])}, {left_str} left):**\n"
            f"**{label}** — {detail}\n\n"
            f"📚 **Today's Focus:** {subj}\n"
            + (f"🗂️ **Topics:** {s['topics']}\n\n" if s.get("topics") else "\n")
            + (f"⏭️ **Up next at {_fmt_time_12h(next_block['start'])}:** {next_block['label']}\n\n" if next_block else "")
            + f"Want me to quiz you, explain a concept, or help with anything?"
        )
    elif next_block:
        start_min = _time_to_minutes(next_block["start"])
        mins_until = max(1, start_min - cur_min)
        until_str = _fmt_duration(mins_until)
        active_key = f"{t.isoformat()}:upcoming:{next_block['start']}"

        bubble = (
            f"{salutation} ({time_str}) — Next up in {until_str}: "
            f"{next_block['label']} at {_fmt_time_12h(next_block['start'])}! ({day_tag})"
        )
        chat_intro = (
            f"{salutation} It's **{time_str}** (**{day_tag}** · {s['days_left']} days to GATE).\n\n"
            f"☕ You're between study blocks right now! Grab some water or take a breather.\n"
            f"⏭️ **Up next in {until_str} ({_fmt_time_12h(next_block['start'])} – {_fmt_time_12h(next_block['end'])}):**\n"
            f"**{next_block['label']}** — {next_block['detail']}\n\n"
            f"📚 **Today's Focus:** {subj}\n"
            + (f"🗂️ **Topics:** {s['topics']}\n\n" if s.get("topics") else "\n")
            + f"Ready to prep for the next block, or want to chat?"
        )
    else:
        active_key = f"{t.isoformat()}:done"
        bubble = (
            f"{salutation} ({time_str}) — All blocks wrapped for {day_tag}! "
            f"Rest up for tomorrow's 6:00 AM start ♡"
        )
        chat_intro = (
            f"{salutation} It's **{time_str}** (**{day_tag}** · {s['days_left']} days to GATE).\n\n"
            f"🌙 Today's scheduled study blocks are all done! Great job putting in the work on **{subj}**.\n"
            f"💤 Wind down, review any quick notes if you want, and aim for solid sleep before **6:00 AM** tomorrow.\n\n"
            f"Anything you want to wrap up before calling it a night?"
        )

    return {
        "time": time_str,
        "active_key": active_key,
        "bubble": bubble,
        "chat_intro": chat_intro,
        "current_block": active_block,
        "next_block": next_block,
    }


def get_gate_war_room_snapshot() -> dict[str, Any]:
    """Read live GATE_2027 War Room telemetry (KB, performance, error log, digest)."""
    import sqlite3

    root = HERE.parent / "GATE_2027"
    sched = get_today_schedule()

    perf_path = root / "PERFORMANCE_DB.json"
    err_path = root / "ERROR_BOOK" / "error_db.json"
    digest_path = root / "DAILY_DIGEST.md"
    rev_path = root / "REVISION_TRACKER" / "SPACED_REPETITION.md"
    kb_path = root / "kb.sqlite"

    perf: dict[str, Any] = {}
    if perf_path.exists():
        try:
            perf = json.loads(perf_path.read_text(encoding="utf-8"))
        except Exception:
            perf = {}

    errors_count = 0
    if err_path.exists():
        try:
            err_data = json.loads(err_path.read_text(encoding="utf-8"))
            errors_count = len(err_data.get("errors", []))
        except Exception:
            errors_count = 0

    kb_chunks = 0
    if kb_path.exists():
        try:
            conn = sqlite3.connect(str(kb_path))
            kb_chunks = int(conn.execute("SELECT count(*) FROM kb_chunks").fetchone()[0])
            conn.close()
        except Exception:
            kb_chunks = 0

    digest_lines: list[str] = []
    if digest_path.exists():
        try:
            for line in digest_path.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if s.startswith("- ") and not s.startswith("-    "):
                    digest_lines.append(s[2:].strip())
        except Exception:
            pass

    revisions_due = 0
    if rev_path.exists():
        try:
            for line in rev_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("|") and "Pending first study session" not in line and not line.startswith("| Item") and not line.startswith("|---"):
                    revisions_due += 1
        except Exception:
            pass

    subjects_dict = perf.get("subjects", {})
    subjects = [
        {
            "name": name,
            "status": info.get("status", "NOT STARTED"),
            "attempted": info.get("attempted", 0),
            "correct": info.get("correct", 0),
            "pyqs_solved": info.get("pyqs_solved", 0),
            "weak_topics": info.get("weak_topics", []),
        }
        for name, info in subjects_dict.items()
    ]
    mastered_count = sum(1 for s in subjects if s["status"] == "MASTERED")
    overall = perf.get("overall", {})

    return {
        "schedule": sched,
        "primary_paper": perf.get("primary_paper", "CS"),
        "kb_chunks": kb_chunks,
        "overall": {
            "pyqs_solved": overall.get("pyqs_solved", 0),
            "questions_attempted": overall.get("questions_attempted", 0),
            "questions_correct": overall.get("questions_correct", 0),
            "accuracy_pct": overall.get("accuracy_pct"),
            "mocks_taken": overall.get("mocks_taken", 0),
            "mastered_subjects": mastered_count,
            "total_subjects": len(subjects) or 11,
        },
        "errors_count": errors_count,
        "revisions_due": revisions_due,
        "subjects": subjects,
        "digest_lines": digest_lines[:6],
        "next_milestone": "Saturday Timed Sectional Test (12 Dec 2026)",
    }


DIAGNOSTIC_ROUND_1 = [
    {
        "id": "DIAG_R1_Q1",
        "subject": "Engineering Mathematics",
        "topic": "Conditional Probability",
        "marks": 1,
        "prompt": "1. **[Probability — 1m]** Two fair 6-sided dice are rolled. What is P(sum = 8 | dice show different numbers)? (Give exact fraction, e.g. 2/15, or 'skip')",
        "accept": ["2/15", "4/30", "0.133", "0.1333"],
        "answer_display": "2/15 (4/30)",
        "explanation": "Total outcomes with different numbers = 36 - 6 = 30. Sum = 8 pairs with different numbers: (2,6), (6,2), (3,5), (5,3) -> 4 outcomes ((4,4) is excluded). So 4/30 = 2/15.",
        "trap_category": "Misread question / Sample-space restriction missed",
    },
    {
        "id": "DIAG_R1_Q2",
        "subject": "Programming & DS",
        "topic": "C Pointers & Array Decay",
        "marks": 1,
        "prompt": "2. **[C Programming — 1m]** On 64-bit (sizeof(int)=4, sizeof(int*)=8), what does `printf(\"%zu\", sizeof(arr)/sizeof(arr[0]));` print inside `void f(int arr[10])`?",
        "accept": ["2"],
        "answer_display": "2",
        "explanation": "In a function parameter, `int arr[10]` decays to `int *arr`. Thus `sizeof(arr)` is `sizeof(int*) = 8`, and `8 / 4 = 2`.",
        "trap_category": "Conceptual misunderstanding (array-to-pointer decay)",
    },
    {
        "id": "DIAG_R1_Q3",
        "subject": "Algorithms",
        "topic": "Master Theorem / Recurrences",
        "marks": 2,
        "prompt": "3. **[Algorithms — 2m]** Tight asymptotic bound Theta(.) for T(n) = 2T(n/2) + n log n?",
        "accept": ["n log^2 n", "nlog^2n", "n (log n)^2", "n(logn)^2", "n log2 n", "n*log^2(n)", "theta(n log^2 n)", "theta(n (log n)^2)", "n log2n"],
        "answer_display": "Theta(n log^2 n)",
        "explanation": "a=2, b=2 -> n^(log_2 2) = n. Since f(n) = n log^1 n (Master Theorem Case 2 with k=1), T(n) = Theta(n log^(k+1) n) = Theta(n log^2 n).",
        "trap_category": "Formula applied incorrectly (Master Theorem Case 2 k+1)",
    },
]


def _normalize_ans(s: str) -> str:
    import re
    s = s.lower().strip()
    s = s.replace("θ", "theta").replace("²", "^2").replace(" ", "")
    return re.sub(r"[^a-z0-9/^.*()]", "", s)


def handle_gate_chat(text: str) -> tuple[bool, str]:
    """Handle GATE diagnostic, grading, and status commands deterministically."""
    import re
    low = text.strip().lower()
    root = HERE.parent / "GATE_2027"
    perf_path = root / "PERFORMANCE_DB.json"
    err_path = root / "ERROR_BOOK" / "error_db.json"
    err_md_path = root / "ERROR_BOOK" / "MASTER_ERROR_BOOK.md"

    is_start = any(k in low for k in ("diagnostic round 1", "start diagnostic", "/gate diag", "start gate 2027 diagnostic"))
    if is_start:
        if perf_path.exists():
            perf = json.loads(perf_path.read_text(encoding="utf-8"))
            perf["active_session"] = "DIAG_R1"
            perf_path.write_text(json.dumps(perf, indent=2), encoding="utf-8")
        qs = "\n\n".join(q["prompt"] for q in DIAGNOSTIC_ROUND_1)
        return True, (
            "🎯 **GATE 2027 Diagnostic — Round 1 (6 min, no guessing)**\n\n"
            f"{qs}\n\n"
            "Reply in one message like:\n"
            "`1: 2/15, 2: 2, 3: n log^2 n` *(or `skip` for any you don't know)*."
        )

    # Check if user is submitting answers like "1: ... 2: ... 3: ..."
    matches = re.findall(r"(?:^|[,;\n\s])\s*([123])\s*[:=\-]\s*([^,;\n]+)", text.strip())
    if matches:
        ans_map = {k: v.strip() for k, v in matches}
        perf = json.loads(perf_path.read_text(encoding="utf-8")) if perf_path.exists() else {"overall": {}, "subjects": {}, "diagnostic_history": []}
        err_data = json.loads(err_path.read_text(encoding="utf-8")) if err_path.exists() else {"schema_version": 1, "errors": []}

        correct_cnt = 0
        lines = ["📊 **Diagnostic Round 1 — Graded & Saved**\n"]
        today_str = date.today().isoformat()

        for idx, q in enumerate(DIAGNOSTIC_ROUND_1, 1):
            raw = ans_map.get(str(idx), "skip")
            norm = _normalize_ans(raw)
            is_skip = norm in ("", "skip", "idk", "dontknow", "na")
            is_ok = (not is_skip) and any(_normalize_ans(a) in norm or norm == _normalize_ans(a) for a in q["accept"])

            subj = q["subject"]
            s_rec = perf.setdefault("subjects", {}).setdefault(subj, {"status": "NOT STARTED", "attempted": 0, "correct": 0, "pyqs_solved": 0, "weak_topics": []})
            s_rec["attempted"] = s_rec.get("attempted", 0) + 1

            if is_ok:
                correct_cnt += 1
                s_rec["correct"] = s_rec.get("correct", 0) + 1
                if s_rec["status"] == "NOT STARTED":
                    s_rec["status"] = "PRACTICING"
                lines.append(f"✅ **Q{idx} ({subj}):** Correct (`{raw}`) — {q['explanation']}")
            else:
                s_rec["status"] = "WEAK"
                if q["topic"] not in s_rec.setdefault("weak_topics", []):
                    s_rec["weak_topics"].append(q["topic"])
                cat = "Incomplete knowledge (skipped)" if is_skip else q["trap_category"]
                err_data["errors"].append({
                    "date": today_str,
                    "subject": subj,
                    "topic": q["topic"],
                    "question_id": q["id"],
                    "user_answer": raw,
                    "correct_answer": q["answer_display"],
                    "category": cat,
                    "resolved": False,
                })
                lines.append(f"❌ **Q{idx} ({subj}):** `{raw}` → **Ans:** `{q['answer_display']}`\n   • *Gap:* {cat}\n   • *Fix:* {q['explanation']}")

        ov = perf.setdefault("overall", {})
        ov["questions_attempted"] = ov.get("questions_attempted", 0) + len(DIAGNOSTIC_ROUND_1)
        ov["questions_correct"] = ov.get("questions_correct", 0) + correct_cnt
        att = ov["questions_attempted"]
        ov["accuracy_pct"] = round(ov["questions_correct"] * 100.0 / att, 1) if att else None
        perf.setdefault("diagnostic_history", []).append({"date": today_str, "round": 1, "score": f"{correct_cnt}/3"})
        perf["active_session"] = None
        perf["updated_at"] = datetime.now().isoformat(timespec="seconds")

        perf_path.write_text(json.dumps(perf, indent=2), encoding="utf-8")
        err_path.write_text(json.dumps(err_data, indent=2), encoding="utf-8")

        if err_md_path.exists():
            new_rows = [
                f"| {e['date']} | {e['subject']} / {e['topic']} | {e['question_id']} | {e['category']} | User: `{e['user_answer']}` vs `{e['correct_answer']}` | Review & retest | {date.today().isoformat()} | No |"
                for e in err_data["errors"][-3:]
            ]
            if new_rows:
                txt = err_md_path.read_text(encoding="utf-8")
                txt = txt.replace("| — | — | *No errors logged yet (Diagnostic Round 1 pending)* | — | — | — | — | — |\n", "")
                err_md_path.write_text(txt.rstrip() + "\n" + "\n".join(new_rows) + "\n", encoding="utf-8")

        lines.append(f"\n**Score:** `{correct_cnt}/3` · **Overall Accuracy:** `{ov['accuracy_pct']}%` · **Errors Logged:** `{len(err_data['errors'])}`")
        lines.append("Check the **GATE** tab for updated Subject Mastery & Error count!")
        return True, "\n".join(lines)

    if low.startswith("/gate"):
        snap = get_gate_war_room_snapshot()
        ov = snap["overall"]
        return True, (
            f"🎯 **GATE 2027 Status (Day {snap['schedule']['day_num']}/72 · {snap['schedule']['days_left']}d left)**\n"
            f"• **KB:** {snap['kb_chunks']} chunks indexed\n"
            f"• **Accuracy:** {ov['accuracy_pct'] if ov['accuracy_pct'] is not None else 'N/A'}% | **Errors:** {snap['errors_count']} | **Mastered:** {ov['mastered_subjects']}/{ov['total_subjects']}\n"
            f"• Type `start diagnostic` to run Round 1!"
        )

    return False, ""


if __name__ == "__main__":
    import json
    sched = get_today_schedule()
    print(json.dumps(sched, indent=2, default=str))
    print("\n" + "─" * 60)
    print(get_schedule_summary())
