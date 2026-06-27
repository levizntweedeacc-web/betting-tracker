"""Evaluation metrics - the heart of validating whether an edge is real.

CLV (Closing Line Value) is the single most reliable signal of a genuine edge:
consistently taking prices better than the (no-vig) closing line is what
separates skill from variance. Profit over a small sample proves nothing.
"""

from __future__ import annotations

from collections.abc import Sequence


def beat_close(odds_taken: float, closing_odds: float) -> bool:
    """True if the price taken was better (higher) than the closing price."""
    return odds_taken > closing_odds


def clv_pct(odds_taken: float, closing_odds: float) -> float:
    """Simple odds-based CLV: odds_taken / closing_odds - 1.

    Positive means you locked in a better price than the close. Does not remove
    the vig from the closing line - use `clv_ev` for the rigorous version.
    """
    return odds_taken / closing_odds - 1.0


def clv_ev(odds_taken: float, novig_closing_prob: float) -> float:
    """Rigorous CLV in EV terms, priced at the closing fair probability.

    = novig_closing_prob * odds_taken - 1. Positive means that, judged by the
    market's best final estimate of the true probability, your bet had positive
    expected value. This is the metric to track over many bets.
    """
    return novig_closing_prob * odds_taken - 1.0


def settle_profit(stake: float, odds_taken: float, won: bool) -> float:
    """Profit/loss of a settled bet (excludes the returned stake on a win)."""
    return stake * (odds_taken - 1.0) if won else -stake


def yield_pct(profits: Sequence[float], stakes: Sequence[float]) -> float:
    """Total profit divided by total amount staked (a.k.a. ROI on turnover)."""
    total_staked = sum(stakes)
    if total_staked == 0:
        return 0.0
    return sum(profits) / total_staked


def hit_rate(results: Sequence[bool]) -> float:
    """Fraction of bets won."""
    if not results:
        return 0.0
    return sum(1 for r in results if r) / len(results)


def max_drawdown(profits: Sequence[float]) -> float:
    """Largest peak-to-trough drop of the cumulative profit curve (<= 0)."""
    cumulative = 0.0
    peak = 0.0
    worst = 0.0
    for p in profits:
        cumulative += p
        peak = max(peak, cumulative)
        worst = min(worst, cumulative - peak)
    return worst


def summarise(
    profits: Sequence[float],
    stakes: Sequence[float],
    results: Sequence[bool],
    clv_values: Sequence[float] | None = None,
) -> dict[str, float]:
    """Aggregate the headline metrics for a set of settled bets."""
    n = len(profits)
    summary = {
        "n_bets": float(n),
        "total_staked": float(sum(stakes)),
        "total_profit": float(sum(profits)),
        "yield_pct": yield_pct(profits, stakes),
        "hit_rate": hit_rate(results),
        "max_drawdown": max_drawdown(profits),
    }
    if clv_values:
        summary["avg_clv"] = sum(clv_values) / len(clv_values)
        summary["pct_beating_close"] = sum(1 for c in clv_values if c > 0) / len(
            clv_values
        )
    return summary
