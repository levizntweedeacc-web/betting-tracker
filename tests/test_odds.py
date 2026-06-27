import math

import pytest

from fvs.value.odds import (
    implied_probability,
    no_vig_odds,
    novig_prob_for_market,
    overround,
    remove_vig_proportional,
)


def test_implied_probability():
    assert implied_probability(2.0) == pytest.approx(0.5)
    assert implied_probability(4.0) == pytest.approx(0.25)


def test_implied_probability_rejects_invalid():
    with pytest.raises(ValueError):
        implied_probability(1.0)


def test_overround_has_margin():
    # A fair two-way market is 2.0/2.0; a real one is shorter on both sides.
    assert overround([2.0, 2.0]) == pytest.approx(1.0)
    assert overround([1.90, 1.90]) > 1.0


def test_remove_vig_sums_to_one():
    probs = remove_vig_proportional([1.90, 3.50, 4.20])
    assert math.isclose(sum(probs), 1.0, abs_tol=1e-9)


def test_no_vig_odds_are_longer():
    raw = [1.90, 1.90]
    fair = no_vig_odds(raw)
    assert all(f > r for f, r in zip(fair, raw, strict=True))


def test_novig_prob_for_market_keys():
    out = novig_prob_for_market({"home": 2.0, "draw": 3.5, "away": 4.0})
    assert set(out) == {"home", "draw", "away"}
    assert math.isclose(sum(out.values()), 1.0, abs_tol=1e-9)
