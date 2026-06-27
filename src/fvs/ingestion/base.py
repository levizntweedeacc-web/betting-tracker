"""Provider-agnostic ingestion interface.

Concrete providers (mock for development, real APIs for production) implement
`BaseProvider`. Keeping a clean interface means the rest of the system never
depends on a specific data vendor.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class FixtureDTO:
    provider_fixture_id: str
    league: str
    season: str
    home_team: str
    away_team: str
    kickoff_utc: datetime
    home_goals: int | None = None
    away_goals: int | None = None


@dataclass(frozen=True)
class OddsDTO:
    provider_fixture_id: str
    bookmaker: str
    market: str
    selection: str
    decimal_odds: float
    captured_at_utc: datetime
    is_closing: bool = False


@dataclass(frozen=True)
class MatchEventDTO:
    provider_fixture_id: str
    minute: int
    event_type: str  # "goal", "red_card", ...
    team: str
    captured_at_utc: datetime


class BaseProvider(ABC):
    """Interface every data provider must implement."""

    name: str = "base"

    @abstractmethod
    def get_results(self, league: str, season: str) -> list[FixtureDTO]:
        """Historical, finished fixtures with scores (to train the model)."""

    @abstractmethod
    def get_upcoming(self, league: str) -> list[FixtureDTO]:
        """Scheduled fixtures to predict and look for value on."""

    @abstractmethod
    def get_odds(self, provider_fixture_id: str) -> list[OddsDTO]:
        """Current odds across bookmakers for a fixture."""

    @abstractmethod
    def get_live_events(self, provider_fixture_id: str) -> list[MatchEventDTO]:
        """Live in-play events for a fixture."""
