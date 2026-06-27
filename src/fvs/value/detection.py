"""Value-bet and arbitrage detection.

A "value bet" is one whose expected value (using your model probability) is
positive beyond a minimum edge. Arbitrage exists when the best available prices
across bookmakers for every outcome of a complete market imply a booksum < 1.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from fvs.value.odds import implied_probability


def expected_value(prob: float, decimal_odds: float) -> float:
    """EV per unit staked. 0.05 means +5% expected return on the stake."""
    return prob * decimal_odds - 1.0


@dataclass(frozen=True)
class ValueOpportunity:
    selection: str
    decimal_odds: float
    model_prob: float
    edge: float  # = expected_value

    @property
    def fair_odds(self) -> float:
        return 1.0 / self.model_prob if self.model_prob > 0 else float("inf")


def find_value(
    model_probs: Mapping[str, float],
    offered_odds: Mapping[str, float],
    min_edge: float,
) -> list[ValueOpportunity]:
    """Return selections where model EV >= min_edge, best edge first."""
    out: list[ValueOpportunity] = []
    for selection, odds in offered_odds.items():
        if selection not in model_probs:
            continue
        p = model_probs[selection]
        edge = expected_value(p, odds)
        if edge >= min_edge:
            out.append(ValueOpportunity(selection, odds, p, edge))
    out.sort(key=lambda v: v.edge, reverse=True)
    return out


@dataclass(frozen=True)
class ArbitrageOpportunity:
    booksum: float
    margin: float  # guaranteed return fraction, e.g. 0.012 = 1.2%
    stakes: dict[str, float]  # fraction of total stake per selection
    odds: dict[str, float]


def detect_arbitrage(
    best_odds: Mapping[str, float],
) -> ArbitrageOpportunity | None:
    """Detect a sure-bet across a complete market given the best price per outcome.

    `best_odds` must cover every mutually exclusive, collectively exhaustive
    outcome of the market (e.g. home/draw/away). Returns None if no arb exists.
    """
    booksum = sum(implied_probability(o) for o in best_odds.values())
    if booksum >= 1.0:
        return None
    stakes = {
        sel: implied_probability(o) / booksum for sel, o in best_odds.items()
    }
    margin = (1.0 / booksum) - 1.0
    return ArbitrageOpportunity(
        booksum=booksum, margin=margin, stakes=stakes, odds=dict(best_odds)
    )
