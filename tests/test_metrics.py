import pytest

from fvs.evaluation.metrics import (
    beat_close,
    clv_ev,
    clv_pct,
    hit_rate,
    max_drawdown,
    settle_profit,
    summarise,
    yield_pct,
)


def test_beat_close():
    assert beat_close(2.10, 2.00) is True
    assert beat_close(1.95, 2.00) is False


def test_clv_pct():
    assert clv_pct(2.10, 2.00) == pytest.approx(0.05)


def test_clv_ev_positive_when_price_beats_fair():
    # no-vig closing prob 0.50 -> fair odds 2.0; took 2.1 -> EV = 0.5*2.1-1 = 0.05
    assert clv_ev(2.10, 0.50) == pytest.approx(0.05)
    assert clv_ev(1.90, 0.50) == pytest.approx(-0.05)


def test_settle_profit():
    assert settle_profit(10, 2.5, won=True) == pytest.approx(15.0)
    assert settle_profit(10, 2.5, won=False) == pytest.approx(-10.0)


def test_yield_pct():
    assert yield_pct([15, -10], [10, 10]) == pytest.approx(0.25)
    assert yield_pct([], []) == 0.0


def test_hit_rate():
    assert hit_rate([True, False, True, True]) == pytest.approx(0.75)
    assert hit_rate([]) == 0.0


def test_max_drawdown():
    # cumulative: +10, +5(-5), +25(new peak), +15(-10 from 25) -> worst -10
    assert max_drawdown([10, -5, 20, -10]) == pytest.approx(-10.0)
    assert max_drawdown([5, 5, 5]) == pytest.approx(0.0)


def test_summarise_includes_clv():
    s = summarise([15, -10], [10, 10], [True, False], clv_values=[0.05, -0.01])
    assert s["n_bets"] == 2
    assert s["avg_clv"] == pytest.approx(0.02)
    assert s["pct_beating_close"] == pytest.approx(0.5)
