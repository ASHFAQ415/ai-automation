"""CLI tool to mint signed single-use approval tokens for operators.

Usage:
    python -m app.cli.approve --scope dot_write --dot web_design --session s123 --prompt-file path/to/prompt.txt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.services.approval_tokens import MAX_TTL_SECONDS, mint_token


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli.approve",
        description="Mint a signed single-use approval token.",
    )
    parser.add_argument(
        "--scope",
        required=True,
        help="Approval scope (e.g. 'dot_write', 'sandbox_promote').",
    )
    parser.add_argument(
        "--dot",
        default=None,
        help="Canonical dot name (required for dot_write scope).",
    )
    parser.add_argument(
        "--session",
        default=None,
        help="Session ID or sandbox ID to bind.",
    )
    parser.add_argument(
        "--prompt-file",
        default=None,
        help="Path to a text file containing the exact prompt string (read as UTF-8 without stripping).",
    )
    parser.add_argument(
        "--ttl",
        type=int,
        default=MAX_TTL_SECONDS,
        help=f"Token time-to-live in seconds (default: {MAX_TTL_SECONDS}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    prompt_content = None
    if args.prompt_file:
        prompt_path = Path(args.prompt_file)
        if not prompt_path.is_file():
            sys.stderr.write(f"Error: Prompt file not found: {args.prompt_file}\n")
            return 1
        prompt_content = prompt_path.read_text(encoding="utf-8")

    try:
        token = mint_token(
            scope=args.scope,
            dot_name=args.dot,
            session_id=args.session,
            prompt=prompt_content,
            ttl_seconds=args.ttl,
        )
        sys.stdout.write(f"{token}\n")
        return 0
    except Exception as exc:
        sys.stderr.write(f"Error minting approval token: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())

