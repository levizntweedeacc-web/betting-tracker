# CLAUDE.md — Football Value System

## What this project is
- Tracks football matches and **measures whether a betting edge exists** via
  paper-trading and Closing Line Value (CLV). It never places bets.
- Profitability is a hypothesis to test, not a given. Reliable CLV measurement
  is itself the success condition. Full plan: `docs/PLAN.md`.

## Non-negotiable guardrails
- **Never write code that places bets.** Alerts only. `scripts/check_no_bet_placement.py`
  and `tests/test_guardrails.py` enforce this — keep them passing.
- `PAPER_TRADING_ONLY` (config, default true) gates every real-money path.
- **NL context:** only Ksa-licensed bookmakers are legal; no betting exchanges
  (Betfair/Matchbook); many books share Kambi odds; gambling tax is high/rising.
  Surface (don't hide) any legal/ToS/tax risk.
- **Sharp odds (e.g. Pinnacle) are a fair-value benchmark only.**
- **Odds snapshots are append-only**; always capture the closing line. CLV
  depends on point-in-time odds.

## Commands
- Install: `pip install -e ".[dev]"` (or `pip install -r requirements.txt`)
- Demo (full loop on synthetic data): `python scripts/demo.py`
- Test: `pytest`
- Lint/format: `ruff check .` / `ruff format .`
- Type-check: `mypy src`
- Guardrail check: `python scripts/check_no_bet_placement.py`
- Run tests + lint before every commit.

## Layout
- Package is `fvs` under `src/` (src-layout; tests add `src` to pythonpath).
- `ingestion/` provider interface + `mock.py` (works without keys) + `providers.py` (real stubs).
- `storage/schema.py`, `models/dixon_coles.py`, `value/`, `staking/`,
  `evaluation/`, `alerts/`. Scripts in `scripts/`, docs in `docs/`.

## Conventions
- Python 3.12, full type hints, small single-purpose functions.
- Tests with pytest; prioritise coverage of value, CLV, and staking logic.
- **All timestamps stored in UTC**; convert only at display time.
- Risk params (bankroll, Kelly fraction, caps, min edge) live in config/`.env`,
  never hard-coded. Secrets via `.env` (gitignored); `.env.example` is tracked.
- Pin deps; fixed seeds; version models; store predictions with timestamp + version.

## Validation rules (where this project lives or dies)
- No look-ahead bias: out-of-sample / walk-forward; only data available at the
  decision time.
- Calibration over accuracy: evaluate model probs with Brier + a reliability
  plot (TODO: `models/calibration.py`).
- Reconcile live data against a second source; sync timestamps to one clock.
- Success = positive, statistically meaningful CLV over ≥ 500–1000 paper bets.

## Workflow notes
- Currently Phase 0 done (core + synthetic demo). Next is Phase 1: wire a real
  provider (needs an API key). For large/ambiguous changes, plan first.
- After changing model code, re-check calibration. After changing value/staking
  logic, run its tests.
