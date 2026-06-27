"""Stake sizing via the Kelly criterion (fractional, capped).

Full Kelly maximises long-run log growth but is volatile and assumes your
probability estimate is exactly right - which it never is. Always use a
fraction (e.g. 1/4) and a hard cap.
"""

from __future__ import annotations


def kelly_fraction(prob: float, decimal_odds: float) -> float:
    """Full-Kelly fraction of bankroll. 0 if there is no positive edge.

    f* = (p * o - 1) / (o - 1), clipped at 0.
    """
    if decimal_odds <= 1.0:
        raise ValueError("decimal odds must be > 1.0")
    b = decimal_odds - 1.0
    f = (prob * decimal_odds - 1.0) / b
    return max(0.0, f)


def kelly_stake(
    prob: float,
    decimal_odds: float,
    bankroll: float,
    kelly_fraction_mult: float = 0.25,
    max_stake_fraction: float = 0.02,
) -> float:
    """Recommended stake in currency units.

    Applies fractional Kelly, then caps at `max_stake_fraction` of bankroll.
    Returns 0.0 when there is no edge.
    """
    f_full = kelly_fraction(prob, decimal_odds)
    if f_full <= 0.0:
        return 0.0
    f = f_full * kelly_fraction_mult
    f = min(f, max_stake_fraction)
    return round(f * bankroll, 2)
