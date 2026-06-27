import pytest

from fvs.staking.kelly import kelly_fraction, kelly_stake


def test_kelly_fraction_positive_edge():
    # p=0.6, odds=2.0 -> f* = (0.6*2 - 1)/(2-1) = 0.2
    assert kelly_fraction(0.6, 2.0) == pytest.approx(0.2)


def test_kelly_fraction_zero_when_no_edge():
    assert kelly_fraction(0.5, 2.0) == pytest.approx(0.0)
    assert kelly_fraction(0.4, 2.0) == 0.0  # negative edge -> clipped to 0


def test_kelly_stake_applies_fraction_and_cap():
    # full Kelly 0.2 of 1000 = 200; quarter-Kelly = 50; cap 2% = 20 -> capped.
    stake = kelly_stake(0.6, 2.0, bankroll=1000, kelly_fraction_mult=0.25,
                        max_stake_fraction=0.02)
    assert stake == pytest.approx(20.0)


def test_kelly_stake_uncapped_when_below_cap():
    # quarter-Kelly = 50; cap 10% = 100 -> not capped.
    stake = kelly_stake(0.6, 2.0, bankroll=1000, kelly_fraction_mult=0.25,
                        max_stake_fraction=0.10)
    assert stake == pytest.approx(50.0)


def test_kelly_stake_zero_without_edge():
    assert kelly_stake(0.4, 2.0, bankroll=1000) == 0.0
