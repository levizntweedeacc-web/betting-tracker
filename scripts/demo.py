"""End-to-end demo of the validation loop on synthetic data.

Run:  python scripts/demo.py

It fits the model on a synthetic history, looks for value on upcoming fixtures,
records paper bets, settles them against simulated results, and reports the
metrics that actually matter - especially CLV. No API keys, no real money.
"""

from __future__ import annotations

import pandas as pd

from fvs.alerts.console import ConsoleAlerter
from fvs.config import get_settings
from fvs.evaluation.metrics import clv_ev, settle_profit, summarise
from fvs.ingestion.mock import MockProvider
from fvs.models.dixon_coles import DixonColesModel
from fvs.staking.kelly import kelly_stake
from fvs.value.detection import find_value
from fvs.value.odds import novig_prob_for_market

_MARKET_SELECTIONS = {
    "1X2": ("home_win", "draw", "away_win"),
    "OU_2.5": ("over_2_5", "under_2_5"),
    "BTTS": ("btts_yes", "btts_no"),
}


def selection_won(selection: str, hg: int, ag: int) -> bool:
    return {
        "home_win": hg > ag,
        "draw": hg == ag,
        "away_win": hg < ag,
        "over_2_5": hg + ag >= 3,
        "under_2_5": hg + ag <= 2,
        "btts_yes": hg >= 1 and ag >= 1,
        "btts_no": not (hg >= 1 and ag >= 1),
    }[selection]


def best_opening(odds_dtos) -> dict[str, float]:
    """Best (highest) opening price per selection across bookmakers."""
    best: dict[str, float] = {}
    for o in odds_dtos:
        if o.is_closing:
            continue
        if o.selection not in best or o.decimal_odds > best[o.selection]:
            best[o.selection] = o.decimal_odds
    return best


def main() -> None:
    settings = get_settings()
    print(f"PAPER_TRADING_ONLY = {settings.paper_trading_only}  (real money disabled)\n")

    provider = MockProvider(n_teams=14, seed=7, history_seasons=3)

    # 1) Train the model on history.
    history = pd.DataFrame(
        [
            {
                "home_team": f.home_team,
                "away_team": f.away_team,
                "home_goals": f.home_goals,
                "away_goals": f.away_goals,
            }
            for f in provider.all_results()
        ]
    )
    model = DixonColesModel(max_goals=settings.max_goals)
    model.fit(history, time_decay_xi=settings.time_decay_xi)
    print(f"Fitted Dixon-Coles on {len(history)} matches. "
          f"home_adv={model.home_adv:.3f}, rho={model.rho:.3f}")
    print("Top 5 attacking teams:")
    print(model.ratings().head(5).to_string(index=False))
    print()

    alerter = ConsoleAlerter()
    profits: list[float] = []
    stakes: list[float] = []
    results: list[bool] = []
    clvs: list[float] = []
    examples = 0

    # 2) Look for value on upcoming fixtures and paper-trade it.
    for fx in provider.get_upcoming(provider.league):
        probs = model.predict(fx.home_team, fx.away_team)
        odds = provider.get_odds(fx.provider_fixture_id)
        offered = best_opening(odds)
        closing = provider.closing_odds(fx.provider_fixture_id)
        hg, ag = provider.realised_result(fx.provider_fixture_id)

        opportunities = find_value(probs, offered, settings.min_edge)
        for opp in opportunities:
            stake = kelly_stake(
                opp.model_prob,
                opp.decimal_odds,
                settings.bankroll,
                settings.kelly_fraction,
                settings.max_stake_fraction,
            )
            if stake <= 0:
                continue

            # No-vig closing probability for CLV (rigorous version).
            market = next(m for m, s in _MARKET_SELECTIONS.items() if opp.selection in s)
            close_market = {s: closing[s] for s in _MARKET_SELECTIONS[market]}
            novig_close = novig_prob_for_market(close_market)[opp.selection]

            won = selection_won(opp.selection, hg, ag)
            profit = settle_profit(stake, opp.decimal_odds, won)

            profits.append(profit)
            stakes.append(stake)
            results.append(won)
            clvs.append(clv_ev(opp.decimal_odds, novig_close))

            if examples < 8:
                fixture_label = f"{fx.home_team} v {fx.away_team}"
                alerter.alert(fixture_label, opp)
                examples += 1

    # 3) Report.
    print("\n" + "=" * 60)
    print("PAPER-TRADING SUMMARY (synthetic data)")
    print("=" * 60)
    summary = summarise(profits, stakes, results, clvs)
    rows = {
        "Bets placed": f"{int(summary['n_bets'])}",
        "Total staked": f"{summary['total_staked']:.2f}",
        "Total profit": f"{summary['total_profit']:+.2f}",
        "Yield": f"{summary['yield_pct']:+.2%}",
        "Hit rate": f"{summary['hit_rate']:.1%}",
        "Max drawdown": f"{summary['max_drawdown']:.2f}",
        "Avg CLV (EV vs close)": f"{summary.get('avg_clv', 0):+.2%}",
        "% beating the close": f"{summary.get('pct_beating_close', 0):.1%}",
    }
    for k, v in rows.items():
        print(f"  {k:<24} {v}")
    print("\nReminder: positive results on synthetic data prove the pipeline works,")
    print("not that an edge exists. On real markets, watch CLV over >=500-1000 bets.")


if __name__ == "__main__":
    main()
