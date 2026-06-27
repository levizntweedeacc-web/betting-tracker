"""Deterministic synthetic data provider for development and testing.

Generates a fictional league with hidden "true" team ratings, a match history
to train on, upcoming fixtures, and bookmaker odds (with a built-in margin and
noise). Lets the whole validation loop run end-to-end with zero API keys.

NOTE: because we control the ground truth here, the demo can show the model
finding "value". On real, efficient markets that edge will be far smaller or
absent - which is exactly what the CLV measurement is there to detect.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
from scipy.special import gammaln

from fvs.ingestion.base import (
    BaseProvider,
    FixtureDTO,
    MatchEventDTO,
    OddsDTO,
)

_MARKETS = {
    "1X2": ("home_win", "draw", "away_win"),
    "OU_2.5": ("over_2_5", "under_2_5"),
    "BTTS": ("btts_yes", "btts_no"),
}


def _market_probs(lam: float, mu: float, rho: float, max_goals: int = 10) -> dict[str, float]:
    gk = np.arange(max_goals + 1)
    home_pmf = np.exp(gk * np.log(lam) - lam - gammaln(gk + 1.0))
    away_pmf = np.exp(gk * np.log(mu) - mu - gammaln(gk + 1.0))
    m = np.outer(home_pmf, away_pmf)
    m[0, 0] *= 1.0 - lam * mu * rho
    m[0, 1] *= 1.0 + lam * rho
    m[1, 0] *= 1.0 + mu * rho
    m[1, 1] *= 1.0 - rho
    m = np.clip(m, 0.0, None)
    m /= m.sum()
    i = np.indices(m.shape)
    hg, ag = i[0], i[1]
    over = float(m[(hg + ag) >= 3].sum())
    btts = float(m[(hg >= 1) & (ag >= 1)].sum())
    return {
        "home_win": float(m[hg > ag].sum()),
        "draw": float(np.trace(m)),
        "away_win": float(m[hg < ag].sum()),
        "over_2_5": over,
        "under_2_5": 1.0 - over,
        "btts_yes": btts,
        "btts_no": 1.0 - btts,
    }


def _book_odds(
    true_probs: dict[str, float],
    rng: np.random.Generator,
    noise: float,
    margin: float,
) -> dict[str, float]:
    """Turn fair probabilities into offered odds with noise and a margin."""
    odds: dict[str, float] = {}
    for selections in _MARKETS.values():
        p = np.array([true_probs[s] for s in selections])
        logit = np.log(p) + rng.normal(0.0, noise, size=len(p))
        p_noisy = np.exp(logit)
        p_noisy /= p_noisy.sum()
        for s, pv in zip(selections, p_noisy, strict=True):
            odds[s] = round(float(1.0 / (pv * (1.0 + margin))), 3)
    return odds


class MockProvider(BaseProvider):
    name = "mock"

    def __init__(
        self,
        n_teams: int = 14,
        seed: int = 7,
        history_seasons: int = 3,
        league: str = "Synthetic League",
    ) -> None:
        self.league = league
        rng = np.random.default_rng(seed)
        self.teams = [f"Team {i:02d}" for i in range(1, n_teams + 1)]

        attack = rng.normal(0.0, 0.35, n_teams)
        defence = rng.normal(0.0, 0.30, n_teams)
        self._attack = dict(zip(self.teams, attack - attack.mean(), strict=True))
        self._defence = dict(zip(self.teams, defence - defence.mean(), strict=True))
        self._intercept = float(np.log(1.35))
        self._home_adv = 0.26
        self._rho = -0.06
        self._rng = rng

        self._history = self._simulate_history(history_seasons, rng)
        self._upcoming, self._truth = self._build_upcoming(rng)

    # -- ground truth -------------------------------------------------------
    def _lam_mu(self, home: str, away: str) -> tuple[float, float]:
        lam = np.exp(
            self._intercept + self._home_adv + self._attack[home] - self._defence[away]
        )
        mu = np.exp(self._intercept + self._attack[away] - self._defence[home])
        return float(lam), float(mu)

    def _simulate_history(
        self, seasons: int, rng: np.random.Generator
    ) -> list[FixtureDTO]:
        out: list[FixtureDTO] = []
        start = datetime(2022, 8, 1, tzinfo=UTC)
        fid = 0
        for season in range(seasons):
            for home in self.teams:
                for away in self.teams:
                    if home == away:
                        continue
                    lam, mu = self._lam_mu(home, away)
                    hg = int(rng.poisson(lam))
                    ag = int(rng.poisson(mu))
                    out.append(
                        FixtureDTO(
                            provider_fixture_id=f"H{fid}",
                            league=self.league,
                            season=f"{2022 + season}/{2023 + season}",
                            home_team=home,
                            away_team=away,
                            kickoff_utc=start + timedelta(days=fid % 250 + season * 365),
                            home_goals=hg,
                            away_goals=ag,
                        )
                    )
                    fid += 1
        return out

    def _build_upcoming(
        self, rng: np.random.Generator
    ) -> tuple[list[FixtureDTO], dict[str, dict]]:
        fixtures: list[FixtureDTO] = []
        truth: dict[str, dict] = {}
        kickoff = datetime(2026, 6, 27, 18, 0, tzinfo=UTC)
        fid = 0
        for home in self.teams:
            for away in self.teams:
                if home == away:
                    continue
                pf = f"U{fid}"
                lam, mu = self._lam_mu(home, away)
                tp = _market_probs(lam, mu, self._rho)
                opening = _book_odds(tp, rng, noise=0.10, margin=0.05)
                opening2 = _book_odds(tp, rng, noise=0.10, margin=0.05)
                closing = _book_odds(tp, rng, noise=0.04, margin=0.05)
                hg = int(rng.poisson(lam))
                ag = int(rng.poisson(mu))
                fixtures.append(
                    FixtureDTO(
                        provider_fixture_id=pf,
                        league=self.league,
                        season="2025/2026",
                        home_team=home,
                        away_team=away,
                        kickoff_utc=kickoff + timedelta(hours=fid),
                    )
                )
                truth[pf] = {
                    "true_probs": tp,
                    "opening": {"MockBook": opening, "MockBook2": opening2},
                    "closing": closing,
                    "result": (hg, ag),
                    "kickoff": kickoff + timedelta(hours=fid),
                }
                fid += 1
        return fixtures, truth

    # -- BaseProvider -------------------------------------------------------
    def get_results(self, league: str, season: str) -> list[FixtureDTO]:
        return [f for f in self._history if f.season == season]

    def all_results(self) -> list[FixtureDTO]:
        return list(self._history)

    def get_upcoming(self, league: str) -> list[FixtureDTO]:
        return list(self._upcoming)

    def get_odds(self, provider_fixture_id: str) -> list[OddsDTO]:
        t = self._truth[provider_fixture_id]
        kickoff: datetime = t["kickoff"]
        out: list[OddsDTO] = []
        for book, odds in t["opening"].items():
            for sel, price in odds.items():
                out.append(
                    OddsDTO(
                        provider_fixture_id=provider_fixture_id,
                        bookmaker=book,
                        market=_market_of(sel),
                        selection=sel,
                        decimal_odds=price,
                        captured_at_utc=kickoff - timedelta(days=1),
                        is_closing=False,
                    )
                )
        for sel, price in t["closing"].items():
            out.append(
                OddsDTO(
                    provider_fixture_id=provider_fixture_id,
                    bookmaker="Close",
                    market=_market_of(sel),
                    selection=sel,
                    decimal_odds=price,
                    captured_at_utc=kickoff,
                    is_closing=True,
                )
            )
        return out

    def get_live_events(self, provider_fixture_id: str) -> list[MatchEventDTO]:
        return []  # in-play simulation is left as a future extension

    # -- mock-only helpers used by the demo ---------------------------------
    def realised_result(self, provider_fixture_id: str) -> tuple[int, int]:
        return self._truth[provider_fixture_id]["result"]

    def closing_odds(self, provider_fixture_id: str) -> dict[str, float]:
        return self._truth[provider_fixture_id]["closing"]


def _market_of(selection: str) -> str:
    for market, selections in _MARKETS.items():
        if selection in selections:
            return market
    raise ValueError(f"unknown selection {selection!r}")
