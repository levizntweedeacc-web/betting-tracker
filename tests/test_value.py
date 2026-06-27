import pytest

from fvs.value.detection import (
    detect_arbitrage,
    expected_value,
    find_value,
)


def test_expected_value():
    assert expected_value(0.6, 2.0) == pytest.approx(0.2)
    assert expected_value(0.5, 2.0) == pytest.approx(0.0)
    assert expected_value(0.4, 2.0) == pytest.approx(-0.2)


def test_find_value_flags_only_positive_edge():
    model = {"home_win": 0.60, "draw": 0.25, "away_win": 0.15}
    offered = {"home_win": 2.10, "draw": 3.0, "away_win": 5.0}
    opps = find_value(model, offered, min_edge=0.02)
    selections = {o.selection for o in opps}
    # home_win: 0.6*2.1-1 = 0.26 (value); draw: -0.25; away: -0.25
    assert selections == {"home_win"}
    assert opps[0].edge == pytest.approx(0.26)


def test_find_value_sorted_by_edge():
    model = {"a": 0.5, "b": 0.5}
    offered = {"a": 2.2, "b": 2.5}
    opps = find_value(model, offered, min_edge=0.0)
    assert [o.selection for o in opps] == ["b", "a"]


def test_no_arbitrage_when_booksum_above_one():
    assert detect_arbitrage({"home": 1.90, "draw": 3.5, "away": 4.0}) is None


def test_arbitrage_detected_and_stakes_sum_to_one():
    arb = detect_arbitrage({"home": 2.1, "away": 2.1})
    assert arb is not None
    assert arb.margin > 0
    assert sum(arb.stakes.values()) == pytest.approx(1.0)
