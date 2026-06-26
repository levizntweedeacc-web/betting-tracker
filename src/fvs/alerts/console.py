"""Alerting. The system only *alerts*; it never places bets.

`ConsoleAlerter` is safe and dependency-free. `TelegramAlerter` is a stub to
fill in with your bot token (set FVS_... in .env) inside Claude Code.
"""

from __future__ import annotations

from fvs.value.detection import ValueOpportunity


class ConsoleAlerter:
    def alert(self, fixture: str, opp: ValueOpportunity) -> None:
        print(
            f"[VALUE] {fixture} | {opp.selection} @ {opp.decimal_odds:.2f} "
            f"| model p={opp.model_prob:.3f} fair={opp.fair_odds:.2f} "
            f"| edge={opp.edge:+.1%}"
        )


class TelegramAlerter:
    def __init__(self, bot_token: str, chat_id: str) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id

    def alert(self, fixture: str, opp: ValueOpportunity) -> None:
        raise NotImplementedError(
            "TODO: POST to https://api.telegram.org/bot<token>/sendMessage"
        )
