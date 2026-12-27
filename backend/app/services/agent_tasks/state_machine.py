"""Task state machine — validated, deterministic transitions."""
from __future__ import annotations

# Valid transitions: current_state → set of allowed next states
VALID_TRANSITIONS: dict[str, set[str]] = {
    "created": {"ready"},
    "ready": {"running"},
    "running": {
        "waiting_approval",
        "waiting_input",
        "retry_scheduled",
        "completed",
        "failed",
        "timed_out",
    },
    "waiting_approval": {"running", "cancelled"},
    "waiting_input": {"running"},
    "retry_scheduled": {"running", "failed"},
    # Terminal states — no further transitions
    "completed": set(),
    "failed": set(),
    "cancelled": set(),
    "timed_out": set(),
}

TERMINAL_STATES = {"completed", "failed", "cancelled", "timed_out"}


def transition(current: str, next_state: str) -> str:
    """Validate and return the next state.

    Raises ValueError if the transition is not allowed.
    """
    allowed = VALID_TRANSITIONS.get(current, set())
    if next_state not in allowed:
        raise ValueError(
            f"Invalid task state transition: {current!r} → {next_state!r}. "
            f"Allowed from {current!r}: {sorted(allowed) or 'none (terminal)'}"
        )
    return next_state


def is_terminal(state: str) -> bool:
    """Return True if the state is terminal (no further transitions possible)."""
    return state in TERMINAL_STATES

