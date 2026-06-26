import numpy as np
import pandas as pd
import pytest

from fvs.models.dixon_coles import DixonColesModel


def _synthetic_league(n_teams=12, seasons=4, seed=1):
    rng = np.random.default_rng(seed)
    teams = [f"T{i:02d}" for i in range(n_teams)]
    attack = rng.normal(0, 0.35, n_teams)
    attack -= attack.mean()
    defence = rng.normal(0, 0.30, n_teams)
    defence -= defence.mean()
    intercept, home_adv = np.log(1.35), 0.28
    rows = []
    for _ in range(seasons):
        for i, home in enumerate(teams):
            for j, away in enumerate(teams):
                if i == j:
                    continue
                lam = np.exp(intercept + home_adv + attack[i] - defence[j])
                mu = np.exp(intercept + attack[j] - defence[i])
                rows.append(
                    {
                        "home_team": home,
                        "away_team": away,
                        "home_goals": int(rng.poisson(lam)),
                        "away_goals": int(rng.poisson(mu)),
                    }
                )
    truth = {
        "attack": dict(zip(teams, attack, strict=True)),
        "home_adv": home_adv,
    }
    return pd.DataFrame(rows), truth


def test_fit_and_predict_probabilities_sum_to_one():
    df, _ = _synthetic_league(seed=2)
    model = DixonColesModel(max_goals=10).fit(df)
    p = model.predict("T00", "T01")
    assert p["home_win"] + p["draw"] + p["away_win"] == pytest.approx(1.0, abs=1e-6)
    assert p["over_2_5"] + p["under_2_5"] == pytest.approx(1.0, abs=1e-6)
    assert p["btts_yes"] + p["btts_no"] == pytest.approx(1.0, abs=1e-6)


def test_expected_goals_positive():
    df, _ = _synthetic_league(seed=3)
    model = DixonColesModel().fit(df)
    lam, mu = model.expected_goals("T02", "T03")
    assert lam > 0 and mu > 0


def test_home_advantage_recovered_positive():
    df, truth = _synthetic_league(seed=4)
    model = DixonColesModel().fit(df)
    # With a real home edge in the data, the estimate should be clearly positive.
    assert model.home_adv > 0.1


def test_attack_ratings_correlate_with_truth():
    df, truth = _synthetic_league(seed=5)
    model = DixonColesModel().fit(df)
    teams = list(truth["attack"])
    true_a = np.array([truth["attack"][t] for t in teams])
    est_a = np.array([model.attack[t] for t in teams])
    corr = np.corrcoef(true_a, est_a)[0, 1]
    assert corr > 0.8


def test_predict_unknown_team_raises():
    df, _ = _synthetic_league(seed=6)
    model = DixonColesModel().fit(df)
    with pytest.raises(KeyError):
        model.predict("T00", "Nonexistent FC")


def test_missing_columns_raise():
    model = DixonColesModel()
    with pytest.raises(ValueError):
        model.fit(pd.DataFrame({"home_team": ["A"], "away_team": ["B"]}))
