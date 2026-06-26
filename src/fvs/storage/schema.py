"""Database schema (SQLAlchemy 2.0).

Design notes:
- `odds_snapshots` is APPEND-ONLY. Never update or delete rows; the full
  history of prices over time is what makes CLV measurable. The closing price
  is just the snapshot with `is_closing = True`.
- All timestamps are stored in UTC.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    pass


class Fixture(Base):
    __tablename__ = "fixtures"

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(50))
    provider_fixture_id: Mapped[str] = mapped_column(String(100))
    league: Mapped[str] = mapped_column(String(100))
    season: Mapped[str] = mapped_column(String(20))
    home_team: Mapped[str] = mapped_column(String(100))
    away_team: Mapped[str] = mapped_column(String(100))
    kickoff_utc: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20), default="scheduled")
    home_goals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    away_goals: Mapped[int | None] = mapped_column(Integer, nullable=True)

    odds_snapshots: Mapped[list[OddsSnapshot]] = relationship(
        back_populates="fixture"
    )


class OddsSnapshot(Base):
    """One observed price for one selection at one moment. APPEND-ONLY."""

    __tablename__ = "odds_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    bookmaker: Mapped[str] = mapped_column(String(50))
    market: Mapped[str] = mapped_column(String(50))  # e.g. "1X2", "OU_2.5", "BTTS"
    selection: Mapped[str] = mapped_column(String(50))  # e.g. "home_win"
    decimal_odds: Mapped[float] = mapped_column(Float)
    captured_at_utc: Mapped[datetime] = mapped_column(DateTime)
    is_closing: Mapped[bool] = mapped_column(Boolean, default=False)

    fixture: Mapped[Fixture] = relationship(back_populates="odds_snapshots")


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    model_name: Mapped[str] = mapped_column(String(50))
    model_version: Mapped[str] = mapped_column(String(20))
    market: Mapped[str] = mapped_column(String(50))
    selection: Mapped[str] = mapped_column(String(50))
    probability: Mapped[float] = mapped_column(Float)
    fair_odds: Mapped[float] = mapped_column(Float)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime)


class PaperBet(Base):
    """A simulated bet. The system never places real bets."""

    __tablename__ = "paper_bets"

    id: Mapped[int] = mapped_column(primary_key=True)
    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id"))
    market: Mapped[str] = mapped_column(String(50))
    selection: Mapped[str] = mapped_column(String(50))
    bookmaker: Mapped[str] = mapped_column(String(50))
    odds_taken: Mapped[float] = mapped_column(Float)
    stake: Mapped[float] = mapped_column(Float)
    model_prob: Mapped[float] = mapped_column(Float)
    ev: Mapped[float] = mapped_column(Float)
    placed_at_utc: Mapped[datetime] = mapped_column(DateTime)
    closing_odds: Mapped[float | None] = mapped_column(Float, nullable=True)
    novig_closing_prob: Mapped[float | None] = mapped_column(Float, nullable=True)
    result: Mapped[str | None] = mapped_column(String(10), nullable=True)  # win/loss
    profit: Mapped[float | None] = mapped_column(Float, nullable=True)
    settled_at_utc: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
