"""Configuration and the global paper-trading kill switch.

All tunable risk parameters live here (loaded from environment / .env), never
hard-coded in business logic. `PAPER_TRADING_ONLY` defaults to True and must
gate any code path that would risk real money.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FVS_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Safety -------------------------------------------------------------
    paper_trading_only: bool = True
    """Master switch. While True, no real-money path may execute."""

    # --- Bankroll & staking -------------------------------------------------
    bankroll: float = 1000.0
    kelly_fraction: float = 0.25  # fractional Kelly (e.g. 1/4)
    max_stake_fraction: float = 0.02  # cap any single stake at 2% of bankroll
    max_exposure_fraction: float = 0.25  # cap total open exposure at 25%

    # --- Value detection ----------------------------------------------------
    min_edge: float = 0.02  # only flag opportunities with EV >= 2%
    max_goals: int = 10  # truncation for the score matrix

    # --- Data / infra -------------------------------------------------------
    database_url: str = "sqlite:///fvs.db"
    provider: str = "mock"  # "mock" | "football_data_org" | "api_football"
    football_data_org_key: str = ""
    api_football_key: str = ""

    # --- Time decay for the model ------------------------------------------
    time_decay_xi: float = 0.0  # 0 = no decay; >0 down-weights older matches


def get_settings() -> Settings:
    return Settings()


class RealMoneyDisabledError(RuntimeError):
    """Raised if a real-money path is attempted while paper-trading is on."""


def assert_paper_trading(settings: Settings) -> None:
    """Guard to be called at the top of any (future) real-money code path."""
    if settings.paper_trading_only:
        raise RealMoneyDisabledError(
            "PAPER_TRADING_ONLY is True; real-money execution is disabled. "
            "This project intentionally ships without bet placement."
        )
