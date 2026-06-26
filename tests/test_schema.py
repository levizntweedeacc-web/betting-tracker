from datetime import UTC, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from fvs.storage.schema import Base, Fixture, OddsSnapshot


def test_schema_creates_and_inserts():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        fixture = Fixture(
            provider="mock",
            provider_fixture_id="U1",
            league="Synthetic League",
            season="2025/2026",
            home_team="Team 01",
            away_team="Team 02",
            kickoff_utc=datetime(2026, 6, 27, 18, 0, tzinfo=UTC).replace(tzinfo=None),
        )
        session.add(fixture)
        session.flush()
        session.add(
            OddsSnapshot(
                fixture_id=fixture.id,
                bookmaker="MockBook",
                market="1X2",
                selection="home_win",
                decimal_odds=2.1,
                captured_at_utc=datetime(2026, 6, 26, 18, 0),
                is_closing=False,
            )
        )
        session.commit()

        n = session.scalar(select(OddsSnapshot.id))
        assert n is not None
        assert session.query(Fixture).count() == 1
        assert session.query(OddsSnapshot).count() == 1
