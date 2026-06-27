"""Real data-provider stubs.

These are intentionally NOT implemented. Fill them in inside Claude Code once
you have an API key. Each method must return the same DTOs as the mock provider
so the rest of the system is unchanged.

Suggested starting providers (cheap -> expensive):
- football-data.org : free for top leagues. Good for fixtures/results.
- API-Football      : free tier (~100 req/day), 1200+ leagues, odds included.
- Sportmonks / TheStatsAPI : paid, in-play odds + benchmark prices (e.g. Pinnacle).
- Sportradar        : enterprise, lowest latency.

Read the API docs and add: base URL, auth header, endpoint paths, and a
response->DTO mapping. Respect rate limits and cache responses.
"""

from __future__ import annotations

from fvs.ingestion.base import (
    BaseProvider,
    FixtureDTO,
    MatchEventDTO,
    OddsDTO,
)


class FootballDataOrgProvider(BaseProvider):
    name = "football_data_org"
    BASE_URL = "https://api.football-data.org/v4"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("football-data.org API key is required")
        self.api_key = api_key  # send as header: {"X-Auth-Token": api_key}

    def get_results(self, league: str, season: str) -> list[FixtureDTO]:
        raise NotImplementedError("TODO: GET /competitions/{id}/matches?status=FINISHED")

    def get_upcoming(self, league: str) -> list[FixtureDTO]:
        raise NotImplementedError("TODO: GET /competitions/{id}/matches?status=SCHEDULED")

    def get_odds(self, provider_fixture_id: str) -> list[OddsDTO]:
        raise NotImplementedError("football-data.org has limited odds; consider another source")

    def get_live_events(self, provider_fixture_id: str) -> list[MatchEventDTO]:
        raise NotImplementedError("TODO: poll match detail for in-play events")


class ApiFootballProvider(BaseProvider):
    name = "api_football"
    BASE_URL = "https://v3.football.api-sports.io"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("API-Football key is required")
        self.api_key = api_key  # header: {"x-apisports-key": api_key}

    def get_results(self, league: str, season: str) -> list[FixtureDTO]:
        raise NotImplementedError("TODO: GET /fixtures?league=..&season=..&status=FT")

    def get_upcoming(self, league: str) -> list[FixtureDTO]:
        raise NotImplementedError("TODO: GET /fixtures?league=..&next=..")

    def get_odds(self, provider_fixture_id: str) -> list[OddsDTO]:
        raise NotImplementedError("TODO: GET /odds?fixture=.. (map bookmaker/market/selection)")

    def get_live_events(self, provider_fixture_id: str) -> list[MatchEventDTO]:
        raise NotImplementedError("TODO: GET /fixtures/events?fixture=..")
