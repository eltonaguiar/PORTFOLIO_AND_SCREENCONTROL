# PEER REVIEW REQUEST - top strategies per asset class + $1,000 / $5,000 simulation (paper ledger)

You are a senior quantitative reviewer. I built a per-asset-class strategy ranking and a $1,000 / $5,000 simulation from a closed-pick paper ledger. Review my WORK critically: attack the methodology, attack the strategy selection, and propose optimizations or better (well-known or research-backed) strategies. Do not just restate my numbers - find what is wrong, fragile, overfit, or missing.

## 1. DATA
- Source: https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json (audit.canonical.v1), generated_at 2026-12-22T17:02:24Z, 8,457 closed paper picks, period 2026-02-17 to 2026-12-22. Returns are NET of a cost model: CRYPTO 9.97 bp, EQUITY/ETF/BOND 5 bp, FOREX 2 bp, COMMODITY/FUTURES 15 bp per round trip.
- Class counts: CRYPTO 6,378 | EQUITY 1,121 | ETF 619 | FOREX 278 | BOND 44 | COMMODITY 12 | FUTURES 5.
- 21 of 8,457 rows (0.25%) have corrupted prices in the source feed (e.g. ETHUSDT entry 59.41 -> exit 1,544.26; BNBUSDT entry 5.561 -> exit 433.2; SOLUSDT entry 1,565.05; WIFUSDT short entry 0.1142 -> exit 0.8693 = -99.1%). 9 positive rows add +3,447.55 %-points and 12 negative rows add -707.08. I dropped rows with net pnl > +50% or < -30% (8,436 rows kept).
- With the n>=30 gate, the raw and sanitized rankings are identical; ranking by cumulative net PnL% and by mean net PnL% also give the same top-1 and top-3 in every class.

Sanitized class stats (mean net per trade / win rate / profit factor):
- BOND: n=44, WR 34.09%, mean -0.241%, PF 0.5785, best +2.95%, worst -2.92%
- COMMODITY: n=12, WR 50.0%, mean -0.177%, PF 0.8876, best +6.15%, worst -8.27%
- CRYPTO: n=6357, WR 39.86%, mean -0.228%, PF 0.8638, best +30.10%, worst -20.84%
- EQUITY: n=1121, WR 42.02%, mean -0.793%, PF 0.737, best +37.44%, worst -24.65%
- ETF: n=619, WR 42.97%, mean -0.071%, PF 0.9427, best +19.95%, worst -14.53%
- FOREX: n=278, WR 33.09%, mean -0.243%, PF 0.5331, best +3.81%, worst -7.48%
- FUTURES: n=5, WR 40.0%, mean -1.572%, PF 0.5316, best +5.07%, worst -9.24%

## 2. SELECTION METHOD
- A strategy is eligible with n >= 30 closed trades. Within each asset class, strategies are ranked by cumulative net PnL% (sum of pnl_net_pct). Top-1 = best eligible strategy; top-3 = best three eligible strategies.
- BOND, COMMODITY, FUTURES have no strategy with n >= 30 (max strategy n = 7 / 4 / 5), so they are INSUFFICIENT_N and excluded.

Selected strategies (rank 1/2/3 per class, all eligible strategies listed where < 3):
- CRYPTO #1 TOP-1: momentum_breakout | n=129 | sum +81.06% | mean +0.628% | WR 48.1% | PF 1.18 | 2026-05-10 to 2026-11-05
- CRYPTO #2 TOP-3: prediction_market_consensus | n=79 | sum +59.30% | mean +0.751% | WR 64.6% | PF 2.01 | 2026-12-14 to 2026-12-22
- CRYPTO #3 TOP-3: bb-squeeze-breakout-scout | n=33 | sum +4.57% | mean +0.138% | WR 45.5% | PF 1.06 | 2026-04-19 to 2026-12-03
- CRYPTO #4 : bollinger-squeeze | n=52 | sum -1.64% | mean -0.032% | WR 46.2% | PF 0.99 | 2026-02-23 to 2026-12-03
- CRYPTO #5 : funding-rate-reversal | n=30 | sum -37.49% | mean -1.250% | WR 40.0% | PF 0.70 | 2026-04-01 to 2026-12-20
- CRYPTO #6 : crypto_winners | n=50 | sum -77.42% | mean -1.548% | WR 34.0% | PF 0.24 | 2026-12-02 to 2026-12-19
- CRYPTO #7 : stochrsi_macd_combo | n=152 | sum -89.86% | mean -0.591% | WR 27.0% | PF 0.64 | 2026-04-01 to 2026-12-21
- CRYPTO #8 : MomentumEMA | n=73 | sum -153.28% | mean -2.100% | WR 0.0% | PF 0.00 | 2026-12-22 to 2026-12-22
- CRYPTO #9 : unknown | n=276 | sum -218.39% | mean -0.791% | WR 29.7% | PF 0.68 | 2026-03-02 to 2026-12-22
- CRYPTO #10 : luxalgo_confluence | n=4811 | sum -641.47% | mean -0.133% | WR 41.2% | PF 0.91 | 2026-05-27 to 2026-12-22
- EQUITY #1 TOP-1: donchian-stock-breakout | n=48 | sum +84.81% | mean +1.767% | WR 56.2% | PF 1.65 | 2026-03-09 to 2026-12-21
- EQUITY #2 TOP-3: vol-contraction-scout | n=70 | sum +56.19% | mean +0.803% | WR 45.7% | PF 1.40 | 2026-03-17 to 2026-12-21
- EQUITY #3 TOP-3: Breakout Momentum | n=38 | sum +49.69% | mean +1.308% | WR 65.8% | PF 2.04 | 2026-03-19 to 2026-05-11
- EQUITY #4 : rs-breakout-scout | n=55 | sum +33.92% | mean +0.617% | WR 47.3% | PF 1.42 | 2026-03-12 to 2026-11-27
- EQUITY #5 : Bollinger MR | n=57 | sum +28.18% | mean +0.494% | WR 45.6% | PF 1.37 | 2026-02-21 to 2026-05-06
- EQUITY #6 : vwap-reversion-scout | n=33 | sum +21.12% | mean +0.640% | WR 48.5% | PF 1.19 | 2026-03-19 to 2026-12-18
- EQUITY #7 : macd-hidden-div-scout | n=44 | sum +2.94% | mean +0.067% | WR 45.5% | PF 1.04 | 2026-03-09 to 2026-12-17
- EQUITY #8 : quality-momentum-scout | n=31 | sum -2.31% | mean -0.074% | WR 45.2% | PF 0.94 | 2026-02-27 to 2026-12-01
- EQUITY #9 : top_gainers_momentum | n=33 | sum -2.37% | mean -0.072% | WR 9.1% | PF 0.88 | 2026-04-17 to 2026-12-22
- EQUITY #10 : Classic Momentum | n=46 | sum -16.19% | mean -0.352% | WR 41.3% | PF 0.85 | 2026-02-17 to 2026-05-22
- EQUITY #11 : quality-minus-junk | n=57 | sum -19.35% | mean -0.340% | WR 49.1% | PF 0.78 | 2026-02-21 to 2026-12-17
- EQUITY #12 : adx-trend-scout | n=53 | sum -20.25% | mean -0.382% | WR 43.4% | PF 0.85 | 2026-03-24 to 2026-12-15
- EQUITY #13 : momentum-factor | n=85 | sum -27.83% | mean -0.327% | WR 44.7% | PF 0.85 | 2026-03-13 to 2026-12-22
- EQUITY #14 : price-accel-scout | n=45 | sum -36.48% | mean -0.811% | WR 33.3% | PF 0.70 | 2026-03-19 to 2026-12-22
- EQUITY #15 : stoch-rsi-scout | n=49 | sum -43.80% | mean -0.894% | WR 44.9% | PF 0.59 | 2026-03-12 to 2026-12-17
- EQUITY #16 : rsi-divergence-scout | n=45 | sum -73.27% | mean -1.628% | WR 37.8% | PF 0.48 | 2026-03-09 to 2026-12-21
- EQUITY #17 : penny_stock_picks | n=81 | sum -975.06% | mean -12.038% | WR 7.4% | PF 0.16 | 2026-12-16 to 2026-12-22
- ETF #1 TOP-1: rs-breakout-scout | n=86 | sum +51.01% | mean +0.593% | WR 55.8% | PF 1.62 | 2026-02-26 to 2026-12-10
- ETF #2 TOP-3: adx-trend-scout | n=46 | sum +12.54% | mean +0.273% | WR 52.2% | PF 1.45 | 2026-04-15 to 2026-12-08
- ETF #3 TOP-3: rsi-divergence-scout | n=57 | sum +1.46% | mean +0.026% | WR 40.4% | PF 1.02 | 2026-03-17 to 2026-12-17
- ETF #4 : momentum-factor | n=34 | sum -0.33% | mean -0.010% | WR 50.0% | PF 0.99 | 2026-03-12 to 2026-11-18
- ETF #5 : intermarket-flow-scout | n=110 | sum -8.39% | mean -0.076% | WR 44.5% | PF 0.93 | 2026-03-12 to 2026-12-10
- ETF #6 : quality-minus-junk | n=42 | sum -9.68% | mean -0.230% | WR 33.3% | PF 0.80 | 2026-02-26 to 2026-10-22
- FOREX #1 TOP-1: london-breakout-scout | n=64 | sum -5.36% | mean -0.084% | WR 39.1% | PF 0.67 | 2026-03-11 to 2026-08-10
- FOREX #2 TOP-3: Breakout Momentum | n=37 | sum -16.91% | mean -0.457% | WR 40.5% | PF 0.40 | 2026-03-20 to 2026-05-11
- FOREX #3 TOP-3: forex_zscore_200d_fade | n=33 | sum -23.20% | mean -0.703% | WR 9.1% | PF 0.07 | 2026-12-06 to 2026-12-22

## 3. SIMULATION MODEL
- Each selected (class, strategy) is a bucket. The bucket is 100% invested in its own trades, one at a time, in closed_at order, fully compounded: V <- V * (1 + pnl_net_pct/100).
- Exclusive = one class only (top-1 = 1 bucket; top-3 = 3 buckets at 1/3 each). Mix = equal weight across ALL selected buckets across classes (top-1 x 4 classes = 25% each; top-3 x 4 classes = 12 x 8.33%).
- Max drawdown = largest peak-to-trough fall of the daily marked portfolio equity (equity forward-filled over UTC calendar days). Sharpe = mean/std of daily returns (ddof=1) x sqrt(365). CAGR = (final/initial)^(365/days) - 1. PF = gross winning % / |gross losing %|. Fixed-stake = initial + equal-weighted sum of net PnL% (no compounding).
- $1,000 and $5,000 give the same % path, max drawdown and Sharpe because fractional units are assumed (no lot minimums).

## 4. RESULTS - IN-SAMPLE (selection and simulation on the same period)
| Scenario | n | $1,000 -> | $5,000 -> | Return | Max DD | Sharpe | CAGR | Fixed-stake $1,000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CRYPTO - top1 exclusive | 129 | $1,536.84 | $7,684.19 | +53.68% | 82.7% | 1.31 | +140.2% | $1,810.56 |
| CRYPTO - top3 exclusive | 241 | $1,437.67 | $7,188.36 | +43.77% | 68.5% | 0.98 | +71.0% | $1,483.07 |
| EQUITY - top1 exclusive | 48 | $1,968.63 | $9,843.14 | +96.86% | 40.8% | 1.54 | +137.4% | $1,848.10 |
| EQUITY - top3 exclusive | 156 | $1,704.75 | $8,523.74 | +70.47% | 17.3% | 1.99 | +97.5% | $1,635.65 |
| ETF - top1 exclusive | 86 | $1,605.55 | $8,027.73 | +60.55% | 19.1% | 1.84 | +83.0% | $1,510.13 |
| ETF - top3 exclusive | 189 | $1,235.98 | $6,179.89 | +23.60% | 9.8% | 1.41 | +30.1% | $1,216.73 |
| FOREX - top1 exclusive | 64 | $947.19 | $4,735.95 | -5.28% | 7.0% | -2.00 | -12.2% | $946.43 |
| FOREX - top3 exclusive | 134 | $859.66 | $4,298.29 | -14.03% | 14.0% | -3.33 | -17.6% | $848.45 |
| MIX top1 all eligible classes | 327 | $1,514.55 | $7,572.75 | +51.46% | 56.0% | 0.97 | +66.3% | $1,528.81 |
| MIX top3 all eligible classes | 720 | $1,309.51 | $6,547.57 | +30.95% | 35.4% | 0.97 | +39.0% | $1,295.98 |
| MIX top1 positive classes only | 263 | $1,703.67 | $8,518.35 | +70.37% | 60.2% | 1.08 | +92.0% | $1,722.93 |
| MIX top3 positive classes only | 586 | $1,459.47 | $7,297.33 | +45.95% | 40.3% | 1.14 | +58.9% | $1,445.15 |

Baselines (not selected strategies): whole book of 8,436 rows compounded sequentially at 100% per trade: $1,000 -> <$0.01 (WR 40.0%, PF 0.8352). Class-only whole book: CRYPTO <$0.01 | EQUITY $0.01 | ETF $484.91 | FOREX $499.50 | BOND $897.13 | COMMODITY $971.13 | FUTURES $916.94.

## 5. RESULTS - WALK-FORWARD OUT-OF-SAMPLE (rank on trades before 2026-10-01, trade only 2026-10-01 to 2026-12-22)
| Scenario | n | $1,000 -> | Return | Max DD | Sharpe |
|---|---:|---:|---:|---:|---:|
| WF CRYPTO - top1 | 33 | $203.44 | -79.66% | 81.5% | -7.07 |
| WF CRYPTO - top3 | 205 | $378.92 | -62.11% | 63.3% | -4.75 |
| WF EQUITY - top1 | 11 | $985.67 | -1.43% | 15.8% | 0.07 |
| WF EQUITY - top3 | 22 | $954.69 | -4.53% | 7.9% | -1.09 |
| WF ETF - top1 | 24 | $1,164.61 | +16.46% | 8.0% | 2.67 |
| WF ETF - top3 | 55 | $1,032.52 | +3.25% | 6.3% | 0.92 |
| WF FOREX - top1 | 0 | $1,000.00 | +0.00% | 0.0% | n/a |
| WF FOREX - top3 | 0 | $1,000.00 | +0.00% | 0.0% | n/a |
| WF MIX top1 (train classes) | 68 | $838.43 | -16.16% | 21.3% | -2.30 |
| WF MIX top3 (train classes) | 282 | $827.13 | -17.29% | 18.7% | -4.30 |

The ledger's own audit3 promotion gates say: 0 PROVEN strategies, 0 CANDIDATE, 44 WEAK, 8 KILL, 318 INSUFFICIENT_N; class verdicts CRYPTO WEAK, EQUITY WEAK, ETF WEAK, FOREX KILL, BOND WEAK, COMMODITY/FUTURES INSUFFICIENT_N.

## 6. WHAT I NEED FROM YOU (answer every numbered item explicitly)

Q1. METHODOLOGY ATTACK. List the concrete flaws, biases and invalid assumptions in the ranking + simulation (e.g. selection on the same period, no significance test, survivorship, overlap, cost model, compounding, Sharpe on sparse daily marks, drawdown definition, bucket equal-weighting, multiple testing). For each: why it matters, whether it could flip the conclusion, and the cheapest test or statistic that would settle it.

Q2. STRATEGY-BY-STRATEGY CRITIQUE. For each top-1/top-3 strategy selected (CRYPTO: momentum_breakout, prediction_market_consensus, bb-squeeze-breakout-scout; EQUITY: donchian-stock-breakout, vol-contraction-scout, Breakout Momentum; ETF: rs-breakout-scout, adx-trend-scout, rsi-divergence-scout; FOREX: london-breakout-scout, Breakout Momentum, forex_zscore_200d_fade): is this a known effect, a plausible edge, or likely overfit to this sample? Name the well-known strategy it corresponds to, if any, and say what sample-size / significance / regime evidence would convince you.

Q3. OPTIMIZATIONS. What would you change in the ranking metric (e.g. deflated Sharpe, bootstrap, PBO, t-stat with entry-date clustering, minimum n per strategy, shrink toward zero, regime conditioning, position sizing/vol targeting, risk-parity across buckets instead of equal weight, stop-loss / time-stop, correlation limits), and in the simulation (e.g. bootstrap CIs, block bootstrap, daily mark-to-market, transaction cost model)? Give the exact statistic and threshold you would use.

Q4. BETTER STRATEGIES. Propose well-known or research-found strategies that would fit a dataset of OHLCV bars + closed picks per asset class (crypto 24/7, US equities/ETFs, FX). For each: name, the exact rule, why it has a documented premium, the canonical paper/author, and what data it needs. Only cite references you are confident exist; write 'uncertain' instead of inventing a citation.

Q5. KILL RULES. For each of the 4 evaluable classes, give the single cheapest out-of-sample test that would kill the top-1 strategy, with the pass/fail threshold.

Format: numbered sections Q1..Q5, bullet points, each bullet = one claim + the evidence/test. Be blunt; do not say 'good job'.
