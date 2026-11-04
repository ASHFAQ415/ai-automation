"""Autonomous Instagram Growth & Content Specialist Demo Script.

Demonstrates FALTU's InstagramDot in action:
1. Candidate Hook Scoring & Formula Ranking (hookscore.py & 26 hook formulas)
2. Reel Script Pacing & Timecoded Beat Sheet (beats.py @ 165 wpm)
3. Feed Caption Linter & 125-char Preview Window (caption.py)
4. AI Slop & Mechanical Fingerprint Cleaner (humanize.py & slop.json)
5. Instagram Profile & Bio 12-Factor Rubric Audit (rubric.json)
6. Autonomous Routing & Execution via dots_engine
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app.database import init_db
from app.services.dots_engine import classify_intent
from app.services.instagram.engine import (
    calculate_beats,
    humanize_copy,
    lint_caption,
    score_hooks,
    score_profile,
)

logging.basicConfig(level=logging.WARNING)


async def main():
    print("=" * 75)
    print("   ⚡ FALTU AI ENGINE — AUTONOMOUS INSTAGRAMDOT LIVE DEMO")
    print("=" * 75)

    await init_db()

    # -------------------------------------------------------------------------
    # STEP 1: ROUTER CLASSIFICATION
    # -------------------------------------------------------------------------
    user_query = "Score my 3 Instagram reel hooks and check our caption for hashtag limits"
    print(f"\n[1/5] Inbound User Command: \"{user_query}\"")
    routed_domain = await classify_intent(user_query)
    print(f"      👉 Fast-Path Routed To Dot: [{routed_domain.upper()}] (InstagramDot)")

    # -------------------------------------------------------------------------
    # STEP 2: HOOK SCORING & FORMULA MATCHING
    # -------------------------------------------------------------------------
    print("\n[2/5] Evaluating & Ranking 3 Candidate Reel Hooks against 26 Formulas...")
    candidate_hooks = [
        "Stop scrolling if you want to scale your agency with AI 🔥",
        "I lost $18,000 on one missing contract clause before automating my agency.",
        "Hey guys, today let's talk about n8n workflow tools.",
    ]
    ranked = score_hooks(candidate_hooks)
    for idx, item in enumerate(ranked, 1):
        v_icon = "🟢" if item["verdict"] == "STRONG" else ("🟡" if item["verdict"] == "OK" else "🔴")
        print(f"\n   Rank #{idx}: {v_icon} [{item['verdict']}] Score: {item['overall_score']}/100")
        print(f"   Line: \"{item['hook']}\"")
        for dim, info in item["dimensions"].items():
            print(f"     • {dim.capitalize():<12}: {info['score']:5.1f} | {info['detail']}")
        if item["flags"]:
            print(f"     ⚠️ Dealbreakers Detected: {', '.join(item['flags'])}")

    best_hook = ranked[0]["hook"]
    print(f"\n   🏆 Selected Winner: \"{best_hook}\"")

    # -------------------------------------------------------------------------
    # STEP 3: REEL BEAT TIMECODES & PACING ANALYSIS
    # -------------------------------------------------------------------------
    print("\n[3/5] Pacing 30-Second Reel Script with Timecoded Beat Sheet (@ 165 wpm)...")
    reel_script = (
        f"{best_hook}\n"
        "Here is the exact clause I put in every client agreement now.\n"
        "Section 4: Payment is triggered upon software delivery, not client approval.\n"
        "Approval is an emotional feeling. Delivery is a calendar date.\n"
        "That single sentence saved me $18,000 this quarter."
    )
    beats_result = calculate_beats(reel_script, target_seconds=25.0, wpm=165)
    print(f"   • Total Words: {beats_result['total_words']}")
    print(f"   • Estimated Spoken Duration: {beats_result['total_duration_seconds']}s (Target: {beats_result['target_seconds']}s)")
    print(f"   • Pacing Verdict: {beats_result['pacing_verdict']}")
    print(f"   • Perfect Loop Detected: {'✅ YES' if beats_result['has_loop'] else '❌ NO'}")
    print("\n   TIMECODED BEAT SHEET:")
    print("   " + "-" * 65)
    for b in beats_result["beats"]:
        concrete_tag = "⚓ [Concrete]" if b["concrete"] else "  [Story]"
        print(f"   {b['timecode']} ({b['duration_seconds']:4.1f}s) | {b['role']:<4} | {concrete_tag} {b['text']}")
    print("   " + "-" * 65)
    if beats_result["warnings"]:
        for w in beats_result["warnings"]:
            print(f"   ⚠️ Pacing Warning: {w}")

    # -------------------------------------------------------------------------
    # STEP 4: FEED CAPTION LINTING & 125-CHAR PREVIEW
    # -------------------------------------------------------------------------
    print("\n[4/5] Linting Instagram Feed Caption & 125-Char Feed Preview...")
    raw_caption = (
        "Most agencies lose $18,000 a year on client payment disputes because of one bad contract clause.\n\n"
        "Here is how our autonomous delivery contracts fix cashflow:\n"
        "1. Milestone code gates\n"
        "2. Deterministic verification\n"
        "3. Delivery triggered settlement\n\n"
        "Comment CLAUSE and I will DM you the exact legal template we use.\n\n"
        "#aiautomation #agencyoperations #b2b #contracts #legaltech"
    )
    lint_res = lint_caption(raw_caption, keywords=["contracts", "autonomous"])
    print("   WHAT THE FEED SHOWS BEFORE TAP:")
    print("   ┌────────────────────────────────────────────────────────┐")
    print(f"   │ {lint_res['feed_preview_125']} ... more")
    print("   └────────────────────────────────────────────────────────┘")
    print(f"   • Total Characters: {lint_res['character_count']} / 2200")
    print(f"   • First Line Truncation: {'⚠️ Truncates mid-sentence' if lint_res['has_more_truncated'] else '✅ Clean'}")
    print(f"   • Hashtag Count: {lint_res['hashtag_count']} / 5 ({'✅ Compliant with Dec 2025 cap' if lint_res['hashtag_compliant'] else '❌ Exceeded'})")
    print(f"   • Action Ask: {', '.join(lint_res['asks_detected'])}")
    print(f"   • Overall Quality Score: {lint_res['quality_score']}/100")

    # -------------------------------------------------------------------------
    # STEP 5: COPY HUMANIZER & SLOP REMOVAL
    # -------------------------------------------------------------------------
    print("\n[5/5] Humanizing AI Copy & Profile Rubric Audit...")
    slop_sample = (
        "In a world where automation is a true game-changer—we must dive deep "
        "to unlock the rich tapestry of autonomous client onboarding."
    )
    humanized = humanize_copy(slop_sample)
    print("   Original AI-Slop Copy:")
    print(f"     \"{slop_sample}\"")
    print("   Humanized Operator Copy:")
    print(f"     \"{humanized['cleaned_text']}\"")
    print(f"   • Em Dashes Cleaned: {humanized['em_dashes_normalized']}")
    print(f"   • Structural Cliches Flagged: {len(humanized['structural_tells'])}")

    print("\n   Auditing Instagram Profile Rubric (12 Factors)...")
    profile_audit = score_profile(
        name_field="Mohd Ashfaq | AI Automation",
        handle="ashfaq_ai",
        bio="We build autonomous AI engines that eliminate manual operations for B2B founders.\n$1M+ client revenue automated.\nBook a scoping call below 👇",
        link="https://faltu.agency",
        highlights_count=5,
        has_pinned_three=True,
    )
    print(f"   • Profile Score: {profile_audit['overall_score']}/100 (Grade: {profile_audit['grade']})")
    for item in profile_audit["items"][:5]:
        print(f"     ✓ {item['id']:<18}: {item['points_earned']}/{item['max_points']} pts ({item['notes']})")

    print("\n" + "=" * 75)
    print("   ✅ FALTU INSTAGRAMDOT DEMO COMPLETED SUCCESSFULLY!")
    print("=" * 75)


if __name__ == "__main__":
    asyncio.run(main())
