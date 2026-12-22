# Remediation after the 4-model peer review of the top-strategy analysis

**Date:** 2026-12-22 16:10 EST
**Author:** hermes-deepseek-flash (Hermes local worker, desktop-081g9oh)
**Follows:** [`PEER_REVIEW.md`](PEER_REVIEW.md) (sections 3.1 and 6 list the flaws and next steps implemented here)
**Inputs:** `resolved_closed_picks_net.json` (8,457 rows, 8,436 sanitized; generated_at 2026-12-22T17:02:24Z; rows_sha256 `aadd531536e01b16e3f997fb27843baa188d4b67062161c523ee2ca55d7314d4`), `results.json`, `benchmarks_daily.csv.gz` (daily OHLC via yfinance, auto_adjust=True; 12 ETFs + BTC/ETH; frozen 2026-12-22 16:05 EST)
**Reproduce:** `python remediate_top_strategies.py` -> `remediation_results.json`; `python render_remediation.py` -> this file. `python fetch_benchmarks.py` re-downloads the OHLC CSV.
**Seed:** 20261222; bootstrap B=10000, mean block 10 days; White RC B=2000.

## 0. Bottom line

- **FOREX: KILL.** Top-1 `london-breakout-scout` n=64, sum -5.36%, mean -0.084%, PF 0.67, 0 trades in every walk-forward fold. Its class top-1 is the least-bad loser.
- **Statistical gates: 0 of 36 eligible strategies pass.** Requiring naive t >= 3.0 (Harvey-Liu-Zhu), >= 30 distinct trading days and >= 6 months: 1 has t >= 3.0 (`prediction_market_consensus`, 79 trades in 9 days), 21 have >= 30 trading days, 24 have >= 6 months, **0 pass all three**.
- **Deflated Sharpe Ratio >= 0.95: 0 of 36 at N=36 and 0 of 36 at N=296** (all trials). **PBO (CSCV S=16) = 41.7%** (gate is <= 10%). **White Reality Check p = 0.476** (best bucket `CRYPTO::luxalgo_confluence`; gate p < 0.05).
- **Block bootstrap (10,000 resamples, block 10 days)** of the headline mixes: MIX top-1 $1,000 -> $1,514.55 (95% CI $323.23 to $8,019.29, P(final > $1,000) = 69.1%, P(max DD worse than -25%) = 96.8%); MIX top-3 $1,309.51 (CI $610.24 to $2,950.96); ETF top-1 $1,605.55 (CI $866.10 to $3,331.07, P(loss) = 7.4%).
- **No alpha vs SPY**: daily-OLS alpha t is below 1.65 for every line-up (ETF top-1 t=1.533, EQUITY+ETF t=1.477, EQUITY top-1 t=1.257, MIX top-1 t=0.765; CRYPTO top-1 vs BTC t=1.244). Over the ledger period SPY +7.77%, QQQ +11.62%, BTC-USD -31.32%.
- **Cost stress**: ETF top-1 $1,605.55 (1x) -> $1,538.29 (2x) -> $1,473.82 (3x); MIX top-1 $1,514.55 -> $1,436.80 -> $1,365.60.
- **Multi-fold walk-forward (3 folds, 2 months each, re-selected on each train side)**: MIX top-1 -33.52% compounded (positive folds 1/3), MIX top-3 -25.41%, EQUITY top-1 -21.35%, CRYPTO top-1 -99.27%, **ETF top-1 +5.44%** (fold finals [888.18, 1154.99, 1027.84]).
- **Only ETF `rs-breakout-scout` is a candidate**: in-sample +60.55% ($1,605.55, 86 trades), single-split walk-forward +16.46% (n=24), multi-fold +5.44% (2/3 folds positive), max drawdown 19.1%, alpha t 1.53, 0 statistical gates passed. **CANDIDATE ONLY — not proven, paper forward only.**
- **Research-backed rules on raw OHLCV bars** (12 ETFs, monthly rebalance at month-end close, next open fills, 5 bps/side): full 2010-2026 TSMOM EW CAGR 8.78% / Sharpe 0.737 / maxDD -22.3% vs SPY 13.57% / 0.830 / -33.7%; OOS 2024-2026 TSMOM 13.88% / 1.158 / -12.1% vs SPY 17.03% / 1.053 / -18.8%; XSMOM top-3 OOS 21.69% / 1.308 / -12.9%; EW-12ETF OOS 14.54% / 1.271 / -11.9%. On the ledger window (2026-02-17 to 2026-12-22): TSMOM +4.57%, XSMOM top-3 +21.06%, EW +5.14%, SPY +7.77%, QQQ +11.62%.
- **Recommendation:** stop parameter search in the current ledger (0 of 36 pass any statistical gate; more variants lower DSR further). Fix data ingestion first (entry timestamps, price sanity), run the research-backed rules forward with pre-registered specs, and keep ETF `rs-breakout-scout` in forward paper only.

## 1. Data integrity (section 1 of the peer-review next steps)

| Check | Value |
|---|---|
| `max_abs_pnl_pct_minus_pnl_gross_pct` | 0.0 |
| `max_abs_cost_implied_minus_cost_bps` | 0.0 |
| `won_true_but_net_le_0` | 12 |
| `lost_true_but_net_gt_0` | 0 |
| `distinct_exit_reason_strings` | 1572 |
| `duplicate_ids` | 0 |
| `duplicate_join_keys` | 0 |
| ledger rows / sanitized | 8457 kept of 18438 input; excluded_by_reason {"invalid_row": 8378, "mirror_duplicate": 120, "non_performance_exit": 42, "paper_trade": 1, "quarantined_ledger": 1440} |

**Outlier rule (outcome-based, flagged by the peer review):** drop pnl_net_pct > 50.0 or < -30.0 -> 21 rows: 9 positive rows (+3,447.55 pts) and 12 negative rows (-707.08 pts). The review's critique is accepted: the correct place to reject them is ingestion.

**Recommended ingestion guard (instead of the outcome bucket rule):** reject a row at ingestion when |pnl_gross_pct| > 50 or when the implied exit price = entry_price*(1+pnl_gross_pct/100) differs from the exchange close for that symbol at the exit timestamp by more than 20%; log symbol, side, entry, exit, and the exchange close. Do not drop rows by pnl bucket after the fact.

**Suspicious strategy profiles (data-integrity flags, not used by any n>=30 selection):**

| Strategy | n | in sanitized | class(es) | WR | mean net % | sum net % | distinct closed_at days | first | last |
|---|---:|---:|---|---:|---:|---:|---:|---|---|
| `MomentumEMA` | 73 | 73 | CRYPTO 73 | 0.0% | -2.1 | -153.28 | 1 | 2026-12-22 | 2026-12-22 |
| `penny_stock_picks` | 81 | 81 | EQUITY 81 | 7.41% | -12.04 | -975.06 | 3 | 2026-12-16 | 2026-12-22 |
| `unknown` | 305 | 304 | CRYPTO 277, FOREX 28 | 30.49% | -0.83 | -251.71 | 94 | 2026-03-02 | 2026-12-22 |

## 2. Selection-aware statistics (section 3 of the next steps)

Eligible set: 36 strategies with n >= 30 closed trades on the sanitized ledger (CRYPTO 10, EQUITY 17, ETF 6, FOREX 3). Naive t = mean/(std/sqrt(n)) per trade. Clustered t = close-date (EST) clustered standard error. Distinct days = distinct `closed_at` dates; closes/active day = n / distinct days; closes/span day = n / calendar span days (this is the `closes_per_day` in `peer_review/verification.json`). Months = distinct calendar months.

| Gates | Count |
|---|---:|
| eligible (n >= 30) | 36 |
| naive t >= 3.0 | 1 |
| clustered t >= 3.0 | 0 |
| distinct days >= 30 | 21 |
| months >= 6 | 24 |
| pass all three (t >= 3.0, days >= 30, months >= 6) | 0 |

| Class | Strategy | n | Sum % | Mean % | WR % | Naive t | Clustered t | Days | Span | Close/active day | Close/span day | Months | Best share of sum | DSR N=36 | DSR N=296 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CRYPTO | `momentum_breakout` | 129 | +81.06 | +0.6283 | 48.1 | 0.922 | 0.411 | 45 | 180 | 2.87 | 0.72 | 5 | 14.3 | 0.051 | 0.005 |
| CRYPTO | `prediction_market_consensus` | 79 | +59.30 | +0.7506 | 64.6 | 3.104 | 1.504 | 9 | 9 | 8.78 | 8.78 | 1 | 4.0 | 0.086 | 0.005 |
| CRYPTO | `bb-squeeze-breakout-scout` | 33 | +4.57 | +0.1384 | 45.5 | 0.152 | 0.132 | 24 | 229 | 1.38 | 0.14 | 9 | 278.0 | 0.018 | 0.002 |
| CRYPTO | `bollinger-squeeze` | 52 | -1.64 | -0.0316 | 46.1 | -0.038 | -0.026 | 28 | 284 | 1.86 | 0.18 | 7 | n/a | 0.016 | 0.002 |
| CRYPTO | `funding-rate-reversal` | 30 | -37.49 | -1.2498 | 40.0 | -0.885 | -0.782 | 25 | 264 | 1.20 | 0.11 | 7 | n/a | 0.002 | 0.000 |
| CRYPTO | `crypto_winners` | 50 | -77.42 | -1.5484 | 34.0 | -3.671 | -3.663 | 12 | 18 | 4.17 | 2.78 | 1 | n/a | 0.000 | 0.000 |
| CRYPTO | `stochrsi_macd_combo` | 152 | -89.86 | -0.5912 | 27.0 | -2.179 | -1.947 | 104 | 265 | 1.46 | 0.57 | 9 | n/a | 0.000 | 0.000 |
| CRYPTO | `MomentumEMA` | 73 | -153.28 | -2.0997 | 0.0 | n/a | n/a | 1 | 1 | 73.00 | 73.00 | 1 | n/a | 0.000 | 0.000 |
| CRYPTO | `unknown` | 276 | -218.39 | -0.7913 | 29.7 | -2.439 | -1.723 | 78 | 296 | 3.54 | 0.93 | 10 | n/a | 0.001 | 0.000 |
| CRYPTO | `luxalgo_confluence` | 4811 | -641.47 | -0.1333 | 41.2 | -2.786 | -1.283 | 208 | 210 | 23.13 | 22.91 | 8 | n/a | 0.037 | 0.005 |
| EQUITY | `donchian-stock-breakout` | 48 | +84.81 | +1.7669 | 56.2 | 1.456 | 1.382 | 41 | 288 | 1.17 | 0.17 | 10 | 23.0 | 0.172 | 0.037 |
| EQUITY | `vol-contraction-scout` | 70 | +56.19 | +0.8028 | 45.7 | 1.151 | 1.121 | 58 | 280 | 1.21 | 0.25 | 10 | 28.2 | 0.118 | 0.022 |
| EQUITY | `Breakout Momentum` | 38 | +49.69 | +1.3076 | 65.8 | 1.866 | 1.495 | 16 | 54 | 2.38 | 0.70 | 3 | 16.7 | 0.130 | 0.017 |
| EQUITY | `rs-breakout-scout` | 55 | +33.92 | +0.6168 | 47.3 | 1.061 | 0.997 | 48 | 261 | 1.15 | 0.21 | 9 | 47.7 | 0.093 | 0.015 |
| EQUITY | `Bollinger MR` | 57 | +28.18 | +0.4944 | 45.6 | 0.952 | 0.686 | 26 | 75 | 2.19 | 0.76 | 4 | 33.2 | 0.028 | 0.002 |
| EQUITY | `vwap-reversion-scout` | 33 | +21.12 | +0.6400 | 48.5 | 0.430 | 0.414 | 30 | 275 | 1.10 | 0.12 | 7 | 93.9 | 0.031 | 0.004 |
| EQUITY | `macd-hidden-div-scout` | 44 | +2.94 | +0.0669 | 45.5 | 0.099 | 0.099 | 40 | 284 | 1.10 | 0.15 | 10 | 470.0 | 0.015 | 0.002 |
| EQUITY | `quality-momentum-scout` | 31 | -2.31 | -0.0744 | 45.2 | -0.152 | -0.185 | 29 | 278 | 1.07 | 0.11 | 9 | n/a | 0.007 | 0.001 |
| EQUITY | `top_gainers_momentum` | 33 | -2.37 | -0.0718 | 9.1 | -0.125 | -0.121 | 6 | 251 | 5.50 | 0.13 | 3 | n/a | 0.007 | 0.001 |
| EQUITY | `Classic Momentum` | 46 | -16.19 | -0.3520 | 41.3 | -0.431 | -0.434 | 27 | 95 | 1.70 | 0.48 | 4 | n/a | 0.006 | 0.001 |
| EQUITY | `quality-minus-junk` | 57 | -19.35 | -0.3395 | 49.1 | -0.799 | -0.829 | 50 | 300 | 1.14 | 0.19 | 10 | n/a | 0.001 | 0.000 |
| EQUITY | `adx-trend-scout` | 53 | -20.25 | -0.3820 | 43.4 | -0.509 | -0.456 | 44 | 267 | 1.20 | 0.20 | 10 | n/a | 0.004 | 0.000 |
| EQUITY | `momentum-factor` | 85 | -27.83 | -0.3274 | 44.7 | -0.587 | -0.572 | 71 | 285 | 1.20 | 0.30 | 8 | n/a | 0.003 | 0.000 |
| EQUITY | `price-accel-scout` | 45 | -36.48 | -0.8108 | 33.3 | -0.999 | -0.964 | 39 | 279 | 1.15 | 0.16 | 10 | n/a | 0.001 | 0.000 |
| EQUITY | `stoch-rsi-scout` | 49 | -43.80 | -0.8939 | 44.9 | -1.576 | -1.651 | 41 | 281 | 1.20 | 0.17 | 8 | n/a | 0.000 | 0.000 |
| EQUITY | `rsi-divergence-scout` | 45 | -73.27 | -1.6282 | 37.8 | -1.811 | -1.747 | 43 | 288 | 1.05 | 0.16 | 8 | n/a | 0.000 | 0.000 |
| EQUITY | `penny_stock_picks` | 81 | -975.06 | -12.0378 | 7.4 | -8.954 | -70.651 | 3 | 7 | 27.00 | 11.57 | 1 | n/a | 0.000 | 0.000 |
| ETF | `rs-breakout-scout` | 86 | +51.01 | +0.5932 | 55.8 | 1.912 | 1.628 | 64 | 288 | 1.34 | 0.30 | 10 | 12.7 | 0.260 | 0.073 |
| ETF | `adx-trend-scout` | 46 | +12.54 | +0.2727 | 52.2 | 1.121 | 0.894 | 37 | 238 | 1.24 | 0.19 | 9 | 23.2 | 0.099 | 0.020 |
| ETF | `rsi-divergence-scout` | 57 | +1.46 | +0.0257 | 40.4 | 0.052 | 0.043 | 43 | 276 | 1.33 | 0.21 | 10 | 565.2 | 0.015 | 0.002 |
| ETF | `momentum-factor` | 34 | -0.33 | -0.0097 | 50.0 | -0.024 | -0.023 | 29 | 252 | 1.17 | 0.13 | 7 | n/a | 0.012 | 0.001 |
| ETF | `intermarket-flow-scout` | 110 | -8.39 | -0.0762 | 44.5 | -0.305 | -0.267 | 73 | 274 | 1.51 | 0.40 | 10 | n/a | 0.007 | 0.001 |
| ETF | `quality-minus-junk` | 42 | -9.68 | -0.2305 | 33.3 | -0.628 | -0.619 | 36 | 239 | 1.17 | 0.18 | 9 | n/a | 0.002 | 0.000 |
| FOREX | `london-breakout-scout` | 64 | -5.36 | -0.0837 | 39.1 | -1.459 | -1.364 | 43 | 153 | 1.49 | 0.42 | 5 | n/a | 0.000 | 0.000 |
| FOREX | `Breakout Momentum` | 37 | -16.91 | -0.4570 | 40.5 | -2.255 | -2.399 | 13 | 53 | 2.85 | 0.70 | 3 | n/a | 0.000 | 0.000 |
| FOREX | `forex_zscore_200d_fade` | 33 | -23.20 | -0.7029 | 9.1 | -3.074 | -2.902 | 10 | 17 | 3.30 | 1.94 | 1 | n/a | 0.000 | 0.000 |

**DSR method:** Bailey & Lopez de Prado Deflated Sharpe Ratio on daily bucket returns (0 on non-trade days), variance of trial SRs from the 36 eligible buckets. SR0 at N=36 = 0.1282 (daily SR units); SR0 at N=296 = 0.17261. Max DSR at N=36: 0.260 (ETF::rs-breakout-scout); at N=296: 0.073.

**PBO (CSCV):** S=16, 12,870 splits, 36 strategies, T=309 days -> **PBO = 0.4167** (gate PBO <= 0.10: NO). low PBO means the IS-best bucket tends to stay above the median OOS; it is not an edge test by itself.

**White Reality Check:** B=2000, mean block 10 days, best bucket `CRYPTO::luxalgo_confluence` (mean daily 0.6855%), V=0.1205, **p = 0.4758** -> fail to reject the null that no strategy has positive mean. Gate p < 0.05.

## 3. Stationary block-bootstrap CIs (10,000 resamples, block 10 days)

Resampling the daily portfolio return series of each line-up (same daily marked equity as `results.json`); for each bootstrap path: final $1,000, CAGR, max drawdown, Sharpe x sqrt(365).

| Line-up | Point final | 95% CI final | CAGR % 95% CI | Max DD % 95% CI | Sharpe 95% CI | P(final > $1,000) | P(max DD worse than -25%) |
|---|---:|---|---|---|---|---:|---:|
| MIX top1 (4 classes) | $1,514.55 | [$323.23, $8,019.29] | [-74.81, 1,169.73] | [-78.06, -23.58] | [-1.788, 2.776] | 69.1% | 96.8% |
| MIX top3 (4 classes) | $1,309.51 | [$610.24, $2,950.96] | [-45.17, 273.07] | [-52.26, -11.15] | [-1.453, 2.912] | 75.9% | 54.0% |
| ETF top1 | $1,605.55 | [$866.10, $3,331.07] | [-16.66, 359.52] | [-33.06, -10.06] | [-0.435, 3.993] | 92.7% | 13.0% |
| ETF top3 | $1,235.98 | [$877.49, $1,793.45] | [-14.93, 106.01] | [-23.57, -6.31] | [-0.776, 3.571] | 87.8% | 1.5% |
| EQUITY top1 | $1,968.63 | [$581.32, $7,487.19] | [-49.72, 1,182.56] | [-59.67, -15.16] | [-0.765, 3.523] | 85.2% | 75.3% |
| EQUITY+ETF top1 | $1,787.09 | [$774.79, $4,838.20] | [-26.76, 585.20] | [-42.55, -10.90] | [-0.546, 3.866] | 90.0% | 34.1% |
| CRYPTO top1 | $1,536.84 | [$67.29, $54,229.98] | [-99.58, 328,488.34] | [-96.32, -43.03] | [-3.080, 3.443] | 59.0% | 99.7% |
| WF ETF top1 (>= 2026-10-01) | $1,164.61 | [$975.40, $1,378.84] | [-12.18, 433.90] | [-12.87, -4.08] | [-0.283, 5.330] | 95.6% | 0.0% |

Reading: the in-sample MIX top-1 has a 30.9% bootstrap probability of ending below $1,000 and a 96.8% probability of a drawdown deeper than 25%. The ETF top-1 is the only line-up with P(loss) < 10% and P(max DD < -25%) = 13.0%, but its CI is still wide ($866 to $3,331) and it has no statistical gate pass.

## 4. Cost stress (ledger cost model x1 / x2 / x3)

Net at x2 = pnl_net - (pnl_gross - pnl_net); net at x3 = pnl_net - 2*(pnl_gross - pnl_net).

| Line-up | 1x | 2x | 3x |
|---|---:|---:|---:|
| MIX top1 (4 classes) | $1,514.55 | $1,436.80 | $1,365.60 |
| MIX top3 (4 classes) | $1,309.51 | $1,257.48 | $1,208.85 |
| ETF top1 | $1,605.55 | $1,538.29 | $1,473.82 |
| ETF top3 | $1,235.98 | $1,195.89 | $1,157.17 |
| EQUITY top1 | $1,968.63 | $1,922.42 | $1,877.27 |
| EQUITY+ETF top1 | $1,787.09 | $1,730.36 | $1,675.55 |
| CRYPTO top1 | $1,536.84 | $1,351.35 | $1,188.09 |

## 5. Benchmarks and alpha (section 4/5 of the next steps)

Frozen OHLC snapshot (`benchmarks_daily.csv.gz`, fetched 2026-12-22 16:05 EST; the 2026-12-22 bar was still trading — an earlier 15:50 EST pull gave SPY +59.38% / BTC +2.93% for the 2024-2026 window).

| Window | Start | End | SPY | QQQ | BTC-USD | TLT |
|---|---|---|---:|---:|---:|---:|
| ledger_period | 2026-02-17 | 2026-12-22 | +7.77% | +11.62% | -31.32% | -7.21% |
| 2024-01-01_to_2026-12-22 | 2024-01-02 | 2026-12-22 | +59.55% | +68.56% | +3.11% | -7.41% |
| 2010-01-01_to_2026-12-22 | 2010-01-04 | 2026-12-22 | +765.52% | +1563.79% | +10036.41% | +47.47% |

Daily OLS of each line-up's daily return on SPY daily return over the ledger period (309 calendar days, 2026-02-17 to 2026-12-22; CRYPTO also vs BTC-USD):

| Line-up | Benchmark | Alpha (ann.) | t(alpha) | Beta | R2 | Days |
|---|---|---:|---:|---:|---:|---:|
| MIX top1 (4 classes) | SPY | +72.82% | +0.765 | +1.180 | 0.047 | 309 |
| MIX top3 (4 classes) | SPY | +34.03% | +0.755 | +0.631 | 0.060 | 309 |
| ETF top1 | SPY | +56.08% | +1.533 | +0.563 | 0.071 | 309 |
| ETF top3 | SPY | +22.44% | +1.132 | +0.432 | 0.133 | 309 |
| EQUITY top1 | SPY | +92.15% | +1.257 | +1.072 | 0.065 | 309 |
| EQUITY+ETF top1 | SPY | +70.00% | +1.477 | +0.849 | 0.094 | 309 |
| CRYPTO top1 | SPY | +197.67% | +0.853 | +1.670 | 0.017 | 309 |
| CRYPTO top1 | BTC | +274.71% | +1.244 | +1.610 | 0.108 | 309 |

No line-up has alpha t > 2 (max is ETF top-1 at 1.533). The ledger period was positive for SPY (+7.77%) and QQQ (+11.62%) and sharply negative for BTC (-31.32%); the MIX top-1 is not distinguishable from noise.

## 6. Recommended line-ups after killing FOREX and top-1-negative classes (section 1 of the next steps)

| Line-up | Buckets | In-sample final | Bootstrap 95% CI | Cost 2x / 3x | Single-split WF (>= 2026-10-01) | Multi-fold compounded | Verdict |
|---|---|---:|---|---|---|---:|---|
| ETF top1 | ETF::rs-breakout-scout | $1,605.55 | [$866.10, $3,331.07] | $1,538.29 / $1,473.82 | $1,164.61 (+16.46%, n=24) | +5.44% (2/3 folds positive) | CANDIDATE ONLY — not proven |
| ETF top3 | ETF::rs-breakout-scout, ETF::adx-trend-scout, ETF::rsi-divergence-scout | $1,235.98 | [$877.49, $1,793.45] | $1,195.89 / $1,157.17 | n/a | -7.38% (1/3 folds positive) | NOT_PROVEN — WF +3.25% but multi-fold negative |
| EQUITY top1 | EQUITY::donchian-stock-breakout | $1,968.63 | [$581.32, $7,487.19] | $1,922.42 / $1,877.27 | $985.67 (-1.43%, n=11) | -21.35% (1/3 folds positive) | NOT_PROVEN — in-sample only, WF negative (EQUITY) / no WF |
| EQUITY+ETF top1 | EQUITY::donchian-stock-breakout, ETF::rs-breakout-scout | $1,787.09 | [$774.79, $4,838.20] | $1,730.36 / $1,675.55 | n/a | n/a | NOT_PROVEN — in-sample only, WF negative (EQUITY) / no WF |
| MIX top1 (4 classes) | CRYPTO::momentum_breakout, EQUITY::donchian-stock-breakout, ETF::rs-breakout-scout, FOREX::london-breakout-scout | $1,514.55 | [$323.23, $8,019.29] | $1,436.80 / $1,365.60 | $838.43 (-16.16%, n=68) | -33.52% (1/3 folds positive) | REJECT — WF negative (single-split and multi-fold) |
| MIX top3 (4 classes) | CRYPTO::momentum_breakout, CRYPTO::prediction_market_consensus, CRYPTO::bb-squeeze-breakout-scout, EQUITY::donchian-stock-breakout, EQUITY::vol-contraction-scout, EQUITY::Breakout Momentum, ETF::rs-breakout-scout, ETF::adx-trend-scout, ETF::rsi-divergence-scout, FOREX::london-breakout-scout, FOREX::Breakout Momentum, FOREX::forex_zscore_200d_fade | $1,309.51 | [$610.24, $2,950.96] | $1,257.48 / $1,208.85 | $827.13 (-17.29%, n=282) | -25.41% (1/3 folds positive) | REJECT — WF negative (single-split and multi-fold) |

## 7. Multi-fold walk-forward (section 3 of the next steps)

Three folds of two months; in each fold the ranking is re-computed on trades strictly before the fold start (sanitized, n >= 30, ranked by cumulative net PnL) and the selected buckets are simulated on the fold's test trades only.

| Fold | Train window | Test window | Train rows | Test rows | Eligible classes | MIX top1 | MIX top3 | ETF top1 | EQUITY top1 | CRYPTO top1 |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| fold1 | < 2026-07-01 | 2026-07-01 to 2026-09-01 | 2,014 | 1,921 | CRYPTO, EQUITY, ETF, FOREX | $727.84 (-27.22%, n=1390) | $877.53 (-12.25%, n=1489) | $888.18 (-11.18%, n=20) | $1,012.14 (+1.21%, n=13) | $11.03 (-98.90%, n=1357) |
| fold2 | < 2026-09-01 | 2026-09-01 to 2026-11-01 | 3,935 | 2,022 | CRYPTO, EQUITY, ETF, FOREX | $1,020.51 (+2.05%, n=115) | $1,005.21 (+0.52%, n=189) | $1,154.99 (+15.50%, n=17) | $812.15 (-18.78%, n=18) | $1,114.88 (+11.49%, n=80) |
| fold3 | < 2026-11-01 | 2026-11-01 to 2026-12-23 | 5,957 | 2,479 | CRYPTO, EQUITY, ETF, FOREX | $895.05 (-10.49%, n=29) | $845.59 (-15.44%, n=217) | $1,027.84 (+2.78%, n=15) | $956.75 (-4.32%, n=6) | $595.62 (-40.44%, n=8) |

| Scenario | Fold finals | Compounded final | Compounded return | Positive folds |
|---|---|---:|---:|---:|
| MIX top1 | [727.84, 1020.51, 895.05] | $664.81 | -33.52% | 1/3 |
| MIX top3 | [877.53, 1005.21, 845.59] | $745.90 | -25.41% | 1/3 |
| ETF top1 | [888.18, 1154.99, 1027.84] | $1,054.40 | +5.44% | 2/3 |
| ETF top3 | [959.13, 1015.49, 950.9] | $926.16 | -7.38% | 1/3 |
| EQUITY top1 | [1012.14, 812.15, 956.75] | $786.46 | -21.35% | 1/3 |
| CRYPTO top1 | [11.03, 1114.88, 595.62] | $7.32 | -99.27% | 1/3 |

Selections per fold:
- **fold1** (train < 2026-07-01): top1 {"CRYPTO": "luxalgo_confluence", "EQUITY": "vol-contraction-scout", "ETF": "rs-breakout-scout", "FOREX": "Breakout Momentum"}; top3 {"CRYPTO": ["luxalgo_confluence", "stochrsi_macd_combo", "unknown"], "EQUITY": ["vol-contraction-scout", "Breakout Momentum", "Bollinger MR"], "ETF": ["rs-breakout-scout", "intermarket-flow-scout"], "FOREX": ["Breakout Momentum"]}
- **fold2** (train < 2026-09-01): top1 {"CRYPTO": "momentum_breakout", "EQUITY": "vol-contraction-scout", "ETF": "rs-breakout-scout", "FOREX": "london-breakout-scout"}; top3 {"CRYPTO": ["momentum_breakout", "bollinger-squeeze", "unknown"], "EQUITY": ["vol-contraction-scout", "Breakout Momentum", "rs-breakout-scout"], "ETF": ["rs-breakout-scout", "intermarket-flow-scout", "adx-trend-scout"], "FOREX": ["london-breakout-scout", "Breakout Momentum"]}
- **fold3** (train < 2026-11-01): top1 {"CRYPTO": "momentum_breakout", "EQUITY": "donchian-stock-breakout", "ETF": "rs-breakout-scout", "FOREX": "london-breakout-scout"}; top3 {"CRYPTO": ["momentum_breakout", "bollinger-squeeze", "unknown"], "EQUITY": ["donchian-stock-breakout", "Breakout Momentum", "rs-breakout-scout"], "ETF": ["rs-breakout-scout", "adx-trend-scout", "intermarket-flow-scout"], "FOREX": ["london-breakout-scout", "Breakout Momentum"]}

Reading: the top-1 and top-3 mixes lose money out of sample in 2 of 3 folds (compounded -33.5% / -25.4%). ETF top-1 is positive in 2 of 3 folds (+5.44% compounded) but its fold finals ([$888, $1,155, $1,028]) are small and well within noise. CRYPTO top-1 loses 99% in fold 1.

## 8. Research-backed rules on raw OHLCV bars (section 4 of the next steps)

Universe: SPY, QQQ, TLT, IEF, GLD, DBC, EFA, EEM, XLE, XLV, XLF, XLK (12 ETFs all listed before 2010). Monthly rebalance: signal at month-end close, execution at next trading day's open, 5 bps per side on turnover (10 bps sensitivity shown), no leverage, cash earns 0%. Rules: `tsmom_ew` = equal weight in assets with positive 12-month return; `tsmom_vol` = same but weight proportional to 1/(20-day realised vol); `sma10m` = equal weight in assets above their 200-day SMA; `xsmom_top3` = top-3 by 12-1 month return if positive. Sharpe uses daily returns x sqrt(252).

| Rule | Period | Total % | CAGR % | Max DD % | Sharpe | Days |
|---|---|---:|---:|---:|---:|---:|
| `tsmom_ew` | full_2010_2026 | +313.93 | +8.78 | -22.28 | 0.737 | 4249 |
| `tsmom_ew` | is_2010_2023 | +183.26 | +7.78 | -22.28 | 0.656 | 3502 |
| `tsmom_ew` | oos_2024_2026 | +47.14 | +13.88 | -12.11 | 1.158 | 746 |
| `tsmom_ew` | ledger_window | +4.57 | +5.45 | -12.11 | 0.461 | 214 |
| `tsmom_vol` | full_2010_2026 | +217.98 | +7.09 | -22.81 | 0.704 | 4249 |
| `tsmom_vol` | is_2010_2023 | +138.51 | +6.45 | -22.81 | 0.640 | 3502 |
| `tsmom_vol` | oos_2024_2026 | +34.16 | +10.40 | -11.85 | 1.047 | 746 |
| `tsmom_vol` | ledger_window | +0.69 | +0.82 | -11.85 | 0.128 | 214 |
| `sma10m` | full_2010_2026 | +321.29 | +8.89 | -24.88 | 0.767 | 4249 |
| `sma10m` | is_2010_2023 | +194.22 | +8.07 | -24.88 | 0.699 | 3502 |
| `sma10m` | oos_2024_2026 | +43.80 | +13.01 | -12.53 | 1.115 | 746 |
| `sma10m` | ledger_window | +2.35 | +2.79 | -12.53 | 0.272 | 214 |
| `xsmom_top3` | full_2010_2026 | +454.62 | +10.68 | -41.95 | 0.746 | 4249 |
| `xsmom_top3` | is_2010_2023 | +209.60 | +8.47 | -41.95 | 0.618 | 3502 |
| `xsmom_top3` | oos_2024_2026 | +79.18 | +21.69 | -12.89 | 1.308 | 746 |
| `xsmom_top3` | ledger_window | +21.06 | +25.44 | -12.89 | 1.263 | 214 |
| `tsmom_ew` (10 bps/side) | full_2010_2026 | +303.28 | +8.61 | -22.33 | 0.724 | 4249 |
| benchmark `SPY` | full_2010_2026 | +765.52 | +13.57 | -33.72 | 0.830 | 4268 |
| benchmark `SPY` | is_2010_2023 | +445.52 | +12.90 | -33.72 | 0.788 | 3521 |
| benchmark `SPY` | oos_2024_2026 | +59.55 | +17.03 | -18.76 | 1.053 | 746 |
| benchmark `SPY` | ledger_window | +7.77 | +9.28 | -11.62 | 0.616 | 214 |
| benchmark `QQQ` | full_2010_2026 | +1563.79 | +18.03 | -35.12 | 0.899 | 4268 |
| benchmark `QQQ` | is_2010_2023 | +904.04 | +17.94 | -35.12 | 0.905 | 3521 |
| benchmark `QQQ` | oos_2024_2026 | +68.56 | +19.22 | -22.77 | 0.904 | 746 |
| benchmark `QQQ` | ledger_window | +11.62 | +13.93 | -19.90 | 0.632 | 214 |
| benchmark `EW_12ETF` | full_2010_2026 | +387.71 | +9.79 | -25.74 | 0.815 | 4268 |
| benchmark `EW_12ETF` | is_2010_2023 | +227.43 | +8.85 | -25.74 | 0.733 | 3521 |
| benchmark `EW_12ETF` | oos_2024_2026 | +49.69 | +14.54 | -11.91 | 1.271 | 746 |
| benchmark `EW_12ETF` | ledger_window | +5.14 | +6.12 | -9.67 | 0.557 | 214 |

Notes: Monthly rebalance: signal on month-end close, execution at next trading day open, 5 bps per side on turnover (10 bps sensitivity for tsmom_ew). No leverage; uninvested cash earns 0%. 12 ETFs all listed before 2010 (point-in-time universe, but they are survivors of 2010 so delisted ETFs are absent). BTC-USD/ETH-USD are in benchmarks_daily.csv.gz but excluded from the rule universe because their history starts in 2014/2017.

Reading: over the full 2010-2026 period none of these four textbook rules beats SPY or QQQ on CAGR or Sharpe; their value is drawdown reduction (TSMOM max DD -22.3% vs SPY -33.7%). In the 2024-2026 OOS window XSMOM top-3 (+79.2%, Sharpe 1.308, maxDD -12.9%) beats SPY (+59.6%, 1.053, -18.8%) and QQQ (+68.6%, 0.904, -22.8%), while TSMOM EW trails SPY on return but has a lower drawdown. Over the ledger window (2026-02-17 to 2026-12-22) XSMOM top-3 returned +21.06% vs SPY +7.77%, QQQ +11.62% and equal-weight 12 ETFs +5.14%. The in-sample top-1 ledger baskets were higher in the same window (MIX top-1 +51.46%, ETF top-1 +60.55%, EQUITY top-1 +96.86%) but none of those is out-of-sample: in walk-forward the same line-ups were -16.16% (MIX top-1), +16.46% (ETF top-1, n=24) and -1.43% (EQUITY top-1), and multi-fold -33.5% / +5.4% / -21.4%. These are illustrations of known rules, not a new finding; the OOS window is short (746 trading days) and the 12-ETF universe is a set of 2010 survivors (survivorship bias).

## 9. What did not change, and what the evidence says now

All in-sample figures in `REPORT.md` and `results.json` are unchanged; the independent recomputation here reproduces them:

| Line-up | results.json final | remediation recomputation | Match |
|---|---:|---:|---|
| MIX top1 (4 classes) | $1,514.55 | $1,514.55 | YES |
| MIX top3 (4 classes) | $1,309.51 | $1,309.51 | YES |
| ETF top1 | $1,605.55 | $1,605.55 | YES |
| ETF top3 | $1,235.98 | $1,235.98 | YES |
| EQUITY top1 | $1,968.63 | $1,968.63 | YES |
| CRYPTO top1 | $1,536.84 | $1,536.84 | YES |

What the evidence says now, by gate:

| Gate | Result |
|---|---|
| Multiple testing (naive t >= 3.0, 36 trials) | FAIL — 0/36 pass; best significant naive t is prediction_market_consensus (3.10) but on 79 trades in 9 days |
| Deflated Sharpe Ratio >= 0.95 | FAIL — 0/36 (N=36), 0/36 (N=296) |
| PBO <= 0.10 | FAIL — 0.4167 |
| White RC / SPA p < 0.05 | FAIL — p 0.4758 |
| Effective sample (>= 30 distinct days, >= 6 months) | FAIL — 0/36 pass together with t >= 3.0 |
| Bootstrap CI excludes loss | FAIL for MIX top-1/top-3/EQUITY/CRYPTO; PASS (P(loss) 7.4%) for ETF top-1 only |
| Alpha vs SPY t > 2 | FAIL — max 1.533 (ETF top-1) |
| Cost stress survives 2x/3x | PASS in dollar terms (ETF top-1 $1,538 / $1,474), but no gate above is cleared |
| Data-integrity label quirk | `won` is gross-based: 12 rows have won=True but net <= 0 (tiny gross gains eaten by cost); `lost_true_but_net_gt_0` = 0 |
| Walk-forward positive, >= 30 OOS trades | PARTIAL — ETF top-1 +16.46% on n=24 (< 30); multi-fold +5.44% (2/3 folds); MIX top-1/top-3/EQUITY/CRYPTO negative |

**Verdict:** none of the 12 selected strategies is proven. FOREX is killed. ETF `rs-breakout-scout` is the only candidate for a forward paper slot; the mixes as originally reported (MIX top-1/top-3) fail every statistical and walk-forward gate. The next step is a pre-registered forward test (spec with frozen rule, success criteria and kill rules), not more backtesting.

## 10. Files

| File | What it is |
|---|---|
| `remediate_top_strategies.py` | Computes sections 1-8 -> `remediation_results.json` |
| `render_remediation.py` | Renders this file from `remediation_results.json` |
| `remediation_results.json` | Every number in this document |
| `fetch_benchmarks.py` | Downloads OHLC -> `benchmarks_daily.csv.gz` |
| `benchmarks_daily.csv.gz` | Daily OHLC for SPY, QQQ, TLT, IEF, GLD, DBC, EFA, EEM, XLE, XLV, XLF, XLK, BTC-USD, ETH-USD (yfinance auto_adjust=True) |
| `peer_review_verify.py`, `peer_review/verification.json` | Per-trade t, days, closes/day, metric sensitivity, sqrt(252) Sharpes, data flags |
| `REPORT.md`, `results.json` | Original analysis (unchanged numbers) |
| `PEER_REVIEW.md`, `peer_review/` | The 4-model review, raw answers, prompt, freebuff review |

