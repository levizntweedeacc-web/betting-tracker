"""Dixon-Coles pre-match model.

A bivariate-Poisson-style model for football scorelines (Dixon & Coles, 1997).
Each team has an attack and a defence rating; there is a home advantage and a
low-score dependence correction `rho`. Optional exponential time-decay
down-weights older matches.

Parameterisation (log scale), with attack/defence mean-centred for identifiability:

    lambda_home = exp(intercept + home_adv + attack[home] - defence[away])
    lambda_away = exp(intercept           + attack[away] - defence[home])

Higher attack -> scores more; higher defence -> concedes fewer.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

_REQUIRED_COLUMNS = ("home_team", "away_team", "home_goals", "away_goals")


def _dc_tau(
    x: np.ndarray, y: np.ndarray, lam: np.ndarray, mu: np.ndarray, rho: float
) -> np.ndarray:
    """Dixon-Coles low-score correction, vectorised over matches."""
    tau = np.ones_like(lam, dtype=float)
    m00 = (x == 0) & (y == 0)
    m01 = (x == 0) & (y == 1)
    m10 = (x == 1) & (y == 0)
    m11 = (x == 1) & (y == 1)
    tau[m00] = 1.0 - lam[m00] * mu[m00] * rho
    tau[m01] = 1.0 + lam[m01] * rho
    tau[m10] = 1.0 + mu[m10] * rho
    tau[m11] = 1.0 - rho
    return np.clip(tau, 1e-10, None)


@dataclass
class DixonColesModel:
    max_goals: int = 10
    name: str = "dixon_coles"
    version: str = "0.1.0"

    teams: list[str] = field(default_factory=list)
    attack: dict[str, float] = field(default_factory=dict)
    defence: dict[str, float] = field(default_factory=dict)
    intercept: float = 0.0
    home_adv: float = 0.0
    rho: float = 0.0
    _fitted: bool = False

    # -- fitting ------------------------------------------------------------
    def fit(self, matches: pd.DataFrame, time_decay_xi: float = 0.0) -> DixonColesModel:
        missing = [c for c in _REQUIRED_COLUMNS if c not in matches.columns]
        if missing:
            raise ValueError(f"matches is missing columns: {missing}")

        teams = sorted(set(matches["home_team"]) | set(matches["away_team"]))
        idx = {t: i for i, t in enumerate(teams)}
        n = len(teams)

        home_i = matches["home_team"].map(idx).to_numpy()
        away_i = matches["away_team"].map(idx).to_numpy()
        x = matches["home_goals"].to_numpy().astype(int)
        y = matches["away_goals"].to_numpy().astype(int)

        weights = self._time_weights(matches, time_decay_xi)
        lg_x = gammaln(x + 1.0)
        lg_y = gammaln(y + 1.0)

        def neg_log_likelihood(params: np.ndarray) -> float:
            attack_raw = params[0:n]
            defence_raw = params[n : 2 * n]
            intercept = params[2 * n]
            home_adv = params[2 * n + 1]
            rho = params[2 * n + 2]

            attack = attack_raw - attack_raw.mean()
            defence = defence_raw - defence_raw.mean()

            lam = np.exp(intercept + home_adv + attack[home_i] - defence[away_i])
            mu = np.exp(intercept + attack[away_i] - defence[home_i])

            tau = _dc_tau(x, y, lam, mu, rho)
            ll = weights * (
                np.log(tau)
                + x * np.log(lam) - lam - lg_x
                + y * np.log(mu) - mu - lg_y
            )
            return -float(np.sum(ll))

        init = np.concatenate(
            [
                np.zeros(n),  # attack
                np.zeros(n),  # defence
                [np.log(max(matches[["home_goals", "away_goals"]].mean().mean(), 0.1))],
                [0.25],  # home advantage
                [-0.05],  # rho
            ]
        )
        bounds = [(None, None)] * (2 * n + 2) + [(-0.2, 0.2)]  # bound rho only

        result = minimize(
            neg_log_likelihood, init, method="L-BFGS-B", bounds=bounds
        )

        p = result.x
        attack = p[0:n] - p[0:n].mean()
        defence = p[n : 2 * n] - p[n : 2 * n].mean()

        self.teams = teams
        self.attack = dict(zip(teams, attack, strict=True))
        self.defence = dict(zip(teams, defence, strict=True))
        self.intercept = float(p[2 * n])
        self.home_adv = float(p[2 * n + 1])
        self.rho = float(p[2 * n + 2])
        self._fitted = True
        return self

    @staticmethod
    def _time_weights(matches: pd.DataFrame, xi: float) -> np.ndarray:
        if xi <= 0 or "date" not in matches.columns:
            return np.ones(len(matches))
        dates = pd.to_datetime(matches["date"])
        age_days = (dates.max() - dates).dt.days.to_numpy()
        return np.exp(-xi * age_days)

    # -- prediction ---------------------------------------------------------
    def _check_team(self, team: str) -> None:
        if team not in self.attack:
            raise KeyError(f"unknown team {team!r}; not in training data")

    def expected_goals(self, home_team: str, away_team: str) -> tuple[float, float]:
        self._check_team(home_team)
        self._check_team(away_team)
        lam = np.exp(
            self.intercept + self.home_adv + self.attack[home_team] - self.defence[away_team]
        )
        mu = np.exp(self.intercept + self.attack[away_team] - self.defence[home_team])
        return float(lam), float(mu)

    def score_matrix(self, home_team: str, away_team: str) -> np.ndarray:
        """Normalised P(home_goals=i, away_goals=j) for i,j in 0..max_goals."""
        if not self._fitted:
            raise RuntimeError("model is not fitted")
        lam, mu = self.expected_goals(home_team, away_team)
        gk = np.arange(self.max_goals + 1)
        # Poisson pmf via logs for stability
        home_pmf = np.exp(gk * np.log(lam) - lam - gammaln(gk + 1.0))
        away_pmf = np.exp(gk * np.log(mu) - mu - gammaln(gk + 1.0))
        matrix = np.outer(home_pmf, away_pmf)

        # Dixon-Coles correction on the four low-score cells
        matrix[0, 0] *= 1.0 - lam * mu * self.rho
        matrix[0, 1] *= 1.0 + lam * self.rho
        matrix[1, 0] *= 1.0 + mu * self.rho
        matrix[1, 1] *= 1.0 - self.rho
        matrix = np.clip(matrix, 0.0, None)
        return matrix / matrix.sum()

    def predict(self, home_team: str, away_team: str) -> dict[str, float]:
        """Market probabilities for 1X2, Over/Under 2.5 and BTTS."""
        m = self.score_matrix(home_team, away_team)
        idx = np.indices(m.shape)
        home_goals, away_goals = idx[0], idx[1]

        home_win = float(m[home_goals > away_goals].sum())
        draw = float(np.trace(m))
        away_win = float(m[home_goals < away_goals].sum())
        over = float(m[(home_goals + away_goals) >= 3].sum())
        btts = float(m[(home_goals >= 1) & (away_goals >= 1)].sum())
        lam, mu = self.expected_goals(home_team, away_team)

        return {
            "home_win": home_win,
            "draw": draw,
            "away_win": away_win,
            "over_2_5": over,
            "under_2_5": 1.0 - over,
            "btts_yes": btts,
            "btts_no": 1.0 - btts,
            "exp_home_goals": lam,
            "exp_away_goals": mu,
        }

    def ratings(self) -> pd.DataFrame:
        """Team attack/defence ratings as a tidy DataFrame (for inspection)."""
        return (
            pd.DataFrame(
                {
                    "team": self.teams,
                    "attack": [self.attack[t] for t in self.teams],
                    "defence": [self.defence[t] for t in self.teams],
                }
            )
            .sort_values("attack", ascending=False)
            .reset_index(drop=True)
        )
