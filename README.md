# Football Value System

Track football matches and **measure whether a betting edge actually exists**,
via paper-trading and Closing Line Value (CLV). The system never places bets —
it analyses, flags opportunities, and tracks the metrics that reveal whether an
edge is real.

> Built as a quant/engineering project. Betting markets are efficient and, in
> the Netherlands, the usual edges are largely closed off (no exchange, no
> Pinnacle, high gambling tax, winners get limited). Treat profitability as a
> hypothesis to test — see `docs/PLAN.md`.

## Quickstart
```bash
# 1. Install (using uv, or use pip + a venv)
pip install -e ".[dev]"          # or: pip install -r requirements.txt

# 2. Run the full validation loop on synthetic data (no API keys needed)
python scripts/demo.py

# 3. Run the tests and linter
pytest
ruff check .

# 4. (optional) Enable the guardrail + checks as a git hook
pre-commit install
```

Copy `.env.example` to `.env` to change risk parameters or add API keys.

## What the demo does
Fits a Dixon-Coles model on a synthetic match history, finds value on upcoming
fixtures, records paper bets, settles them against simulated results, and
reports yield, hit rate, drawdown, and CLV. It proves the pipeline works — not
that an edge exists.

## Project map
```
src/fvs/
  config.py        # settings + PAPER_TRADING_ONLY kill switch
  ingestion/       # provider interface, mock provider, real-provider stubs
  storage/         # SQLAlchemy schema (append-only odds snapshots)
  models/          # Dixon-Coles pre-match model
  value/           # odds/no-vig conversion, EV + arbitrage detection
  staking/         # fractional Kelly
  evaluation/      # CLV, ROI/yield, hit rate, drawdown
  alerts/          # console alerter (+ Telegram stub)
scripts/           # demo.py, check_no_bet_placement.py
tests/             # pytest suite
docs/              # PLAN.md, data-providers.md, methodology.md
```

## Next steps (do these in Claude Code)
1. Implement a real provider in `ingestion/providers.py` (start with
   football-data.org or API-Football) — needs an API key in `.env`.
2. Persist odds snapshots + closing lines to the database.
3. Add a calibration report (Brier + reliability plot) for the model.
4. Build the Streamlit dashboard for live fixtures, flagged value, and CLV.
5. Paper-trade for weeks; only revisit real betting if CLV is positive over a
   large sample.

See `CLAUDE.md` for the standing project context Claude Code reads each session.
