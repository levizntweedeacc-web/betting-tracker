# Data providers

Pick the cheapest provider that meets your latency needs, then implement it in
`src/fvs/ingestion/providers.py` against the `BaseProvider` interface. In-play
needs low latency; pre-match is forgiving.

| Provider | Cost | Notes |
|---|---|---|
| football-data.org | Free for top leagues | Great for fixtures/results in Phase 1. Limited odds. |
| API-Football (API-Sports) | Free tier (~100 req/day), paid above | 1200+ leagues, ~15s live updates, odds from many books. Popular starting point. |
| Sportmonks / TheStatsAPI | Paid (~€/$50–130+/mo) | In-play odds + benchmark prices (e.g. Pinnacle), xG. |
| Sportradar | Enterprise ($$$) | Lowest latency; what bookmakers themselves use. |

## Integration checklist
- Store the API key in `.env` (e.g. `FVS_API_FOOTBALL_KEY`), never in code.
- Map each provider response to the DTOs in `ingestion/base.py`.
- Respect rate limits; cache responses; back off on errors.
- Record odds as append-only snapshots; mark the last pre-kickoff snapshot
  `is_closing = True`.
- Reconcile scores/events against a second source where possible.

## Netherlands note
For real betting you must use Ksa-licensed bookmakers; many share Kambi odds.
Pinnacle and betting exchanges are not available in NL, so treat sharp prices as
a benchmark for fair value, not as something you can actually bet.
