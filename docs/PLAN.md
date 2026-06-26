# Project Plan — Live Football Tracking & Betting-Opportunity System

## Objective
Track live football matches and flag potential betting opportunities (value
bets + arbitrage). **The primary purpose is to test — via paper-trading and
Closing Line Value (CLV) — whether a durable edge exists, before risking real
money.** Profitability is a hypothesis. A version that never bets real money
but reliably measures CLV is already a success.

## Honest viability summary
- Football betting markets are highly efficient; persistent, systematic
  inefficiencies are rare, especially in major leagues.
- Bookmaker margins (~3%+) and the high/rising Dutch gambling tax worsen the
  prices you actually get.
- Bookmakers limit or ban consistent winners quickly; in NL there is no betting
  exchange (Betfair/Matchbook) and no Pinnacle, so the usual edges are largely
  closed off.
- Therefore: build the system as a quant/engineering project and a CLV
  measurement tool. Treat real-money betting as something you only consider if
  paper CLV is positive and statistically meaningful over a large sample.

## Guardrails (non-negotiable)
- Never place bets automatically. Alerts only.
- NL: only Ksa-licensed bookmakers; flag (don't hide) any legal/ToS/tax risk.
- Sharp odds (e.g. Pinnacle) are a fair-value benchmark only.
- Default to paper-trading; `PAPER_TRADING_ONLY=true` gates all real-money paths.
- Capture the closing line for every market; odds snapshots are append-only.

## Architecture (see src/fvs/)
1. ingestion — fixtures, live events, odds (REST + WebSocket).
2. storage — append-only odds snapshots, fixtures, predictions, paper bets.
3. models — Dixon-Coles pre-match; in-play goal-expectancy updates (future).
4. value — no-vig conversion, EV + arbitrage detection.
5. staking — fractional Kelly with caps.
6. alerts — console/Telegram (never auto-bet).
7. evaluation — CLV, ROI/yield, hit rate, drawdown.
8. monitoring — latency, uptime, data-quality/reconciliation (future).

## Validation rules (where the project lives or dies)
- No look-ahead bias: out-of-sample / walk-forward; only data available at the
  decision time.
- Calibration over accuracy: evaluate model probabilities with Brier score and
  a calibration (reliability) plot. (TODO: add `models/calibration.py`.)
- Reconcile live data against a second source; sync timestamps to one clock.
- Success = positive, statistically meaningful CLV over ≥ 500–1000 paper bets.

## Phased roadmap (with definition of done)
- **Phase 0 — Setup.** Done: scaffold, guardrails, config, synthetic demo.
- **Phase 1 — Data plumbing.** Implement a real provider (football-data.org or
  API-Football); store odds snapshots + closing lines, reconciled vs a second
  source. *Done when:* live odds and closing lines persist for real fixtures.
- **Phase 2 — Model.** Calibrate Dixon-Coles on real history; add the
  calibration report. *Done when:* probabilities are well-calibrated
  out-of-sample (Brier + plot).
- **Phase 3 — Value + CLV engine.** Flag +EV; log paper bets; dashboard shows
  running CLV/ROI. *Done when:* a growing paper-bet log with CLV exists.
- **Phase 4 (optional) — In-play.** Live model updates; honest latency
  measurement. *Done when:* in-play flags with documented end-to-end latency.
- **Phase 5 — Decision gate.** Only consider tiny real stakes at a licensed
  book if paper CLV is positive and significant; else conclude as a successful
  learning/portfolio project.

## Current status
Phase 0 complete: the analytical and validation core is implemented and tested,
and `python scripts/demo.py` runs the full loop on synthetic data. Next:
Phase 1 (wire a real data provider — needs an API key).
