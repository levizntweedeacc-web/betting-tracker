"""Odds and probability conversions.

Decimal odds throughout. Functions are pure and side-effect free.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence


def implied_probability(decimal_odds: float) -> float:
    """Raw (vig-inclusive) implied probability of a single decimal price."""
    if decimal_odds <= 1.0:
        raise ValueError(f"decimal odds must be > 1.0, got {decimal_odds}")
    return 1.0 / decimal_odds


def overround(odds: Sequence[float]) -> float:
    """Bookmaker overround (a.k.a. vig / booksum) for a complete market.

    Returns the sum of raw implied probabilities. > 1 means margin in the
    bookmaker's favour; the excess over 1 is roughly the hold.
    """
    return sum(implied_probability(o) for o in odds)

def remove_vig_proportional(odds: Sequence[float]) -> list[float]:
    """No-vig (fair) probabilities via the proportional/normalisation method.

    Simple and widely used: divide each raw implied probability by the booksum
    so the result sums to 1. More sophisticated methods exist (Shin,
    logarithmic, power) - see docs/methodology.md - but proportional is a fine
    default and a transparent baseline.
    """
    raw = [implied_probability(o) for o in odds]
    total = sum(raw)
    return [p / total for p in raw]


def no_vig_odds(odds: Sequence[float]) -> list[float]:
    """Fair decimal odds after removing the bookmaker margin."""
    return [1.0 / p for p in remove_vig_proportional(odds)]


def novig_prob_for_market(odds_by_selection: Mapping[str, float]) -> dict[str, float]:
    """Map each selection in a complete market to its no-vig probability."""
    selections = list(odds_by_selection)
    fair = remove_vig_proportional([odds_by_selection[s] for s in selections])
    return dict(zip(selections, fair, strict=True))
