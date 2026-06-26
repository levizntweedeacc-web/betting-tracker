#!/usr/bin/env python3
"""Fail if any bet-placement code is introduced.

This operationalises the core guardrail: the system must only ALERT, never
place real bets. Wired into pre-commit (.pre-commit-config.yaml) and mirrored
by tests/test_guardrails.py so it also runs in CI.

A naming convention keeps it simple: code may *mention* these patterns only in
the allowlisted lines (e.g. this file and the stub docstrings).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

FORBIDDEN = [
    r"\bplace_bet\b",
    r"\bplaceBet\b",
    r"\bsubmit_bet\b",
    r"\bplace_wager\b",
    r"/bet/place",
    r"sendBet",
]

# Files allowed to mention the patterns (guardrail + this checker itself).
ALLOWLIST = {
    "scripts/check_no_bet_placement.py",
    "tests/test_guardrails.py",
}


def scan(root: Path) -> list[str]:
    violations: list[str] = []
    pattern = re.compile("|".join(FORBIDDEN))
    for path in root.rglob("*.py"):
        rel = path.relative_to(root).as_posix()
        if rel in ALLOWLIST:
            continue
        for lineno, line in enumerate(path.read_text().splitlines(), start=1):
            if pattern.search(line):
                violations.append(f"{rel}:{lineno}: {line.strip()}")
    return violations


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    violations = scan(root)
    if violations:
        print("Bet-placement code detected (guardrail violation):")
        for v in violations:
            print(f"  {v}")
        print("\nThis project must only alert, never place bets. Remove these.")
        return 1
    print("OK: no bet-placement code found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
