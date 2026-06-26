"""Mirror of scripts/check_no_bet_placement.py so the guardrail runs in CI too."""

from pathlib import Path

import pytest

# Patterns that would indicate real bet placement (see scripts/check_no_bet_placement.py).
FORBIDDEN = ["place_bet", "placeBet", "submit_bet", "place_wager", "/bet/place", "sendBet"]
ALLOWLIST = {"scripts/check_no_bet_placement.py", "tests/test_guardrails.py"}


def _python_files():
    root = Path(__file__).resolve().parents[1]
    return root, list(root.rglob("*.py"))


def test_no_bet_placement_code():
    root, files = _python_files()
    offenders = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        if rel in ALLOWLIST:
            continue
        text = path.read_text()
        for pat in FORBIDDEN:
            if pat in text:
                offenders.append(f"{rel} contains {pat!r}")
    assert not offenders, (
        "The system must only alert, never place bets:\n" + "\n".join(offenders)
    )


def test_paper_trading_guard_blocks_real_money():
    from fvs.config import RealMoneyDisabledError, Settings, assert_paper_trading

    with pytest.raises(RealMoneyDisabledError):
        assert_paper_trading(Settings(paper_trading_only=True))
