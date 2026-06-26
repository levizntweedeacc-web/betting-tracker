# Methodology

## Model: Dixon-Coles
A bivariate-Poisson-style scoreline model (Dixon & Coles, 1997). Each team has
an attack and a defence rating; there is a home advantage and a low-score
dependence correction `rho`. Fitted by maximum likelihood, with optional
exponential time-decay to down-weight older matches (`time_decay_xi`).

From the fitted model we build a score matrix P(home=i, away=j) and aggregate it
into market probabilities: 1X2, Over/Under 2.5, and BTTS.

Extensions to consider: separate home/away attack, opponent-adjusted xG inputs,
Bayesian/hierarchical priors for sparse teams, and an in-play model that updates
goal expectancy from score, time remaining, and red cards.

## Removing the vig
Bookmaker odds include a margin (the booksum exceeds 1). We convert to fair
probabilities with the **proportional** method (divide each raw implied
probability by the booksum). More accurate alternatives exist — Shin,
logarithmic, and power methods — and are worth comparing for the closing-line
no-vig calculation that underpins CLV.

## Value and edge
EV per unit = `model_prob * decimal_odds - 1`. We flag a selection only when EV
≥ `min_edge` (default 2%) to avoid acting on noise.

## CLV — the key validation metric
- `clv_pct` = `odds_taken / closing_odds - 1` (simple, vig-inclusive).
- `clv_ev` = `novig_closing_prob * odds_taken - 1` (rigorous; priced at the
  market's best final estimate of the true probability).

Consistently positive CLV over a large sample is the strongest available signal
of a genuine edge. Short-run profit is not — variance dominates small samples.

## Avoiding self-deception
- No look-ahead bias: backtest out-of-sample / walk-forward, using only data
  available at the decision time. Odds snapshots are append-only.
- Calibration over accuracy: check Brier score and a reliability plot; a model
  that is "often right" but miscalibrated produces bad value estimates.
- Require a large sample (≥ 500–1000 bets) before drawing any conclusion.
