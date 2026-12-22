# Top strategies per asset class — what $1,000 / $5,000 would be worth

**Computed:** 2026-12-22 14:20–14:32 EST (19:20–19:32 UTC) by hermes-deepseek-flash (Hermes local worker)

**Input:** `resolved_closed_picks_net.json` from https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json — audit3 canonical closed-pick ledger, `generated_at 2026-12-22T17:02:24Z`, schema `audit.canonical.v1`, **8,457 rows**, `rows_sha256 aadd531536e01b16e3f997fb27843baa188d4b67062161c523ee2ca55d7314d4`, period 2026-02-17 → 2026-12-22. Returns are **net** of the ledger cost model (CRYPTO 9.97 bp, EQUITY/ETF/BOND 5 bp, FOREX 2 bp, COMMODITY/FUTURES 15 bp per round trip).

**Code / artefacts in this folder:** `analyze_top_strategies.py` (analysis), `render_report.py` (this report), `results.json` (every number), `resolved_closed_picks_net.json` (input snapshot).

## TL;DR

1. **In-sample, the single best strategy per class looks good in 3 of 4 evaluable classes** (starting with **$1,000**, compounding 100% of the bucket on each trade in close order, net of costs):
   - **EQUITY** `donchian-stock-breakout` (n=48): **$1,968.63** (max DD 40.8%, Sharpe 1.54) — also the best top-1.
   - **ETF** `rs-breakout-scout` (n=86): **$1,605.55** (max DD 19.1%, Sharpe 1.84).
   - **CRYPTO** `momentum_breakout` (n=129): **$1,536.84** (max DD **82.7%**, Sharpe 1.31) — peaked at $7,554 on 2026-09-30 and gave most of it back.
   - **FOREX** `london-breakout-scout` (n=64): **$947.19** (max DD 7.0%, Sharpe −2.00) — the best eligible FOREX strategy is still a loser.
   - **BOND / COMMODITY / FUTURES:** not evaluable — no strategy reaches n≥30 (max n = 7 / 4 / 5).
2. **A mix of the top-1 strategy of all 4 eligible classes: $1,000 → $1,514.55** (+51.5%, max DD 56.0%, Sharpe 0.97, 4 buckets × 25%). **Mix of top-3: $1,000 → $1,309.51** (+31.0%, max DD 35.4%, Sharpe 0.97, 12 buckets × 8.33%). For **$5,000** multiply by 5 exactly ($7,572.75 / $6,547.57) — with fractional sizing the percentage path, max DD and Sharpe are identical.
3. **Out-of-sample the advantage disappears.** Ranking on trades before 2026-10-01 and trading only after it: mix top-1 **$1,000 → $838.43** (−16.2%), mix top-3 **$827.13** (−17.3%), CRYPTO top-1 **$203.44** (−79.7%); only ETF top-1 stayed positive ($1,164.61, +16.5%, n=24). The promotion gates agree: audit3 has 0 PROVEN strategy cells (44 WEAK, 8 KILL, 318 INSUFFICIENT_N).
4. **Data warning:** 21 of 8,457 rows (0.25%) carry implausible prices (e.g. ETHUSDT entry 59.41 with exit 1,544.26 = 1,522.08 stop). 9 of them add +3,447.55 %-points. The published CRYPTO ledger (PF 1.1156, sum +1,292.91%) becomes **PF 0.8638, sum −1,447.55%** after removing them. None of the selected top strategies contains any of the 21 rows.

## 1. Method (exactly what was computed)

- **Selection.** Within each asset class, strategies are ranked by **cumulative net PnL%** (sum of `pnl_net_pct`). A strategy is eligible only with **n ≥ 30** closed trades in the ledger. Sensitivity to the ranking metric: ranking by mean net PnL per trade keeps the same top-3 SET in every class (only the order changes) but changes CRYPTO top-1 to `prediction_market_consensus` (mean +0.751% vs `momentum_breakout` +0.628%) — see section 3. (Corrected 2026-12-22 14:58 EST: an earlier version of this line said the mean ranking gives the same top-1 in every class; that was caused by a bug in `rank(metric='mean')` that re-sorted by total — fixed, and flagged by the Inception peer review.)
- **Outlier handling.** The ranking is run on rows with `pnl_net_pct` in [−30%, +50%] (8,436 of 8,457 rows). Limitation (peer review, 2026-12-22): this drop rule is outcome-based, not a price-sanity test; a production ledger should reject such rows at ingestion by comparing price jumps to exchange OHLC. None of the 21 rows belongs to a selected n≥30 strategy. The 21 dropped rows are listed in Appendix A; they are price-scale corruptions in the source feed (9 positive rows add +3447.55 %-points, 12 negative rows add −707.08). Under the n≥30 gate the raw and sanitized rankings are identical (`top1 raw == sanitized: True`, `top3: True`).
- **Trade simulation.** Each selected (class, strategy) is one bucket. A bucket is 100% invested in its own trades, one at a time, in `closed_at` order, fully compounded: `V ← V × (1 + pnl_net_pct/100)`. Exclusive = one class only (top-1 = 1 bucket, top-3 = 3 buckets at 1/3 each). Mix = equal weight across all selected buckets across classes (top-1 × 4 classes = 25% each; top-3 × 4 classes = 12 × 8.33%).
- **Metrics.** Final value after the last trade; **max drawdown** = largest peak-to-trough fall of the daily marked portfolio equity (equity forward-filled over calendar days, UTC); **Sharpe** = mean/std of daily returns (ddof=1) × √365; **CAGR** = (final/initial)^(365/days) − 1; **PF** = gross winning % / |gross losing %| over the bucket's trades; **fixed-stake** = initial + equal-weighted sum of net PnL% (no compounding).
- **$1,000 vs $5,000.** With fractional units and no minimum lot, $5,000 = 5 × $1,000 on every scenario (exact ratio 5.0000 in `results.json`); the same max DD / Sharpe. It only differs if integer shares/contracts or minimum notionals are imposed, which this model does not.
- **What this is not.** Paper/backtest ledger only; no money-ready claim. Selection and simulation use the same period (in-sample) — section 6 shows the walk-forward result.

## 2. The class picture (sanitized ledger, 8,436 rows)

| Class | n | Win rate | Mean net | Sum net | PF | Best | Worst |
|---|---:|---:|---:|---:|---:|---:|---:|
| CRYPTO | 6,357 | 39.86% | -0.228% | -1,447.55% | 0.8638 | +30.10% | -20.84% |
| EQUITY | 1,121 | 42.02% | -0.793% | -888.73% | 0.737 | +37.44% | -24.65% |
| ETF | 619 | 42.97% | -0.071% | -43.98% | 0.9427 | +19.95% | -14.53% |
| FOREX | 278 | 33.09% | -0.243% | -67.46% | 0.5331 | +3.81% | -7.48% |
| BOND | 44 | 34.09% | -0.241% | -10.60% | 0.5785 | +2.95% | -2.92% |
| COMMODITY | 12 | 50.00% | -0.177% | -2.13% | 0.8876 | +6.15% | -8.27% |
| FUTURES | 5 | 40.00% | -1.572% | -7.86% | 0.5316 | +5.07% | -9.24% |

Raw (unsanitized) CRYPTO for comparison: n 6,378, sum +1,292.91%, PF 1.1141, best +499.90%, worst -99.10% — the published audit3 CRYPTO row (PF 1.1156, net expectancy +0.2052%) is driven by the 21 corrupted rows; every class is negative on sanitized rows.

Published audit3_ledger.json verdicts (generated 2026-12-22T18:33:10Z, 52 tested cells): **0 PROVEN, 0 CANDIDATE, 44 WEAK, 8 KILL, 318 INSUFFICIENT_N** (CRYPTO WEAK, EQUITY WEAK, ETF WEAK, FOREX KILL, BOND WEAK, COMMODITY/FUTURES INSUFFICIENT_N).

## 3. Top 1 and top 3 per class (n ≥ 30, ranked by cumulative net PnL)

| Class | Rank | Strategy | n | Sum net | Mean net | WR | PF | First → last trade |
|---|---:|---|---:|---:|---:|---:|---:|---|
| CRYPTO | 1 | `momentum_breakout` | 129 | +81.06% | +0.628% | 48.1% | 1.18 | 2026-05-10 → 2026-11-05 |
| CRYPTO | 2 | `prediction_market_consensus` | 79 | +59.30% | +0.751% | 64.6% | 2.01 | 2026-12-14 → 2026-12-22 |
| CRYPTO | 3 | `bb-squeeze-breakout-scout` | 33 | +4.57% | +0.138% | 45.5% | 1.06 | 2026-04-19 → 2026-12-03 |
| EQUITY | 1 | `donchian-stock-breakout` | 48 | +84.81% | +1.767% | 56.2% | 1.65 | 2026-03-09 → 2026-12-21 |
| EQUITY | 2 | `vol-contraction-scout` | 70 | +56.19% | +0.803% | 45.7% | 1.40 | 2026-03-17 → 2026-12-21 |
| EQUITY | 3 | `Breakout Momentum` | 38 | +49.69% | +1.308% | 65.8% | 2.04 | 2026-03-19 → 2026-05-11 |
| ETF | 1 | `rs-breakout-scout` | 86 | +51.01% | +0.593% | 55.8% | 1.62 | 2026-02-26 → 2026-12-10 |
| ETF | 2 | `adx-trend-scout` | 46 | +12.54% | +0.273% | 52.2% | 1.45 | 2026-04-15 → 2026-12-08 |
| ETF | 3 | `rsi-divergence-scout` | 57 | +1.46% | +0.026% | 40.4% | 1.02 | 2026-03-17 → 2026-12-17 |
| FOREX | 1 | `london-breakout-scout` | 64 | -5.36% | -0.084% | 39.1% | 0.67 | 2026-03-11 → 2026-08-10 |
| FOREX | 2 | `Breakout Momentum` | 37 | -16.91% | -0.457% | 40.5% | 0.40 | 2026-03-20 → 2026-05-11 |
| FOREX | 3 | `forex_zscore_200d_fade` | 33 | -23.20% | -0.703% | 9.1% | 0.07 | 2026-12-06 → 2026-12-22 |
| BOND | — | *(no strategy with n ≥ 30)* | — | — | — | — | — | — |
| COMMODITY | — | *(no strategy with n ≥ 30)* | — | — | — | — | — | — |
| FUTURES | — | *(no strategy with n ≥ 30)* | — | — | — | — | — | — |

**Sensitivity to ranking by mean net PnL per trade** (instead of cumulative): CRYPTO top-1 becomes `prediction_market_consensus` (n=79, 2026-12-14 → 2026-12-22): $1,000 → $1,773.31 (+77.33%, max DD 11.3%, Sharpe 9.30 — only 9 days / 79 trades, so the Sharpe is not meaningful); the 4-class mix top-1 by mean: $1,000 → $1,573.67 (+57.37%, max DD 19.1%, Sharpe 1.92). EQUITY, ETF and FOREX top-1 are unchanged. The top-3 sets are identical in all 4 classes (order differs).

Classes without an eligible strategy: BOND 44 trades (max strategy n=7), COMMODITY 12 (max 4), FUTURES 5 (max 5). Their best ungated names (e.g. COMMODITY `commodity_momentum` n=4 +13.39%, BOND `bond_tlt_trend_vol_scaled` n=1 +2.95%) are below the sample gate and are not traded in the scenarios.

Without the n≥30 gate the CRYPTO ranking is topped by `strong consensus (alpha_engine, kimi)` n=8, `super consensus (claude_gainer_st, kimi, luxalgo_filters)` n=6, `moderate consensus (genome, incubator_fwd, kimi)` n=3 — all from the corrupted rows (entry 5.561 for BNBUSDT etc.). The gate is what removes them.

## 4. Results for $1,000 and $5,000

### 4.1 Single class only ("exclusive"): top-1 vs top-3

| Scenario | n | Trades window | WR | PF | $1,000 → | $5,000 → | Return | Fixed-stake $1,000 → | Max DD | Sharpe | CAGR |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CRYPTO — top-1 exclusive | 129 | 05-10 → 11-05 | 48.1% | 1.1794 | $1,536.84 | $7,684.19 | +53.68% | $1,810.56 | 82.7% | 1.31 | +140.2% |
| CRYPTO — top-3 exclusive | 241 | 04-19 → 12-22 | 53.1% | 1.2493 | $1,437.67 | $7,188.36 | +43.77% | $1,483.07 | 68.5% | 0.98 | +71.0% |
| EQUITY — top-1 exclusive | 48 | 03-09 → 12-21 | 56.2% | 1.6514 | $1,968.63 | $9,843.14 | +96.86% | $1,848.10 | 40.8% | 1.54 | +137.4% |
| EQUITY — top-3 exclusive | 156 | 03-09 → 12-21 | 53.9% | 1.6011 | $1,704.75 | $8,523.74 | +70.47% | $1,635.65 | 17.3% | 1.99 | +97.5% |
| ETF — top-1 exclusive | 86 | 02-26 → 12-10 | 55.8% | 1.6163 | $1,605.55 | $8,027.73 | +60.55% | $1,510.13 | 19.1% | 1.84 | +83.0% |
| ETF — top-3 exclusive | 189 | 02-26 → 12-17 | 50.3% | 1.3237 | $1,235.98 | $6,179.89 | +23.60% | $1,216.73 | 9.8% | 1.41 | +30.1% |
| FOREX — top-1 exclusive | 64 | 03-11 → 08-10 | 39.1% | 0.6741 | $947.19 | $4,735.95 | -5.28% | $946.43 | 7.0% | -2.00 | -12.2% |
| FOREX — top-3 exclusive | 134 | 03-11 → 12-22 | 32.1% | 0.3455 | $859.66 | $4,298.29 | -14.03% | $848.45 | 14.0% | -3.33 | -17.6% |
| BOND — top-1 / top-3 | — | — | — | — | — | — | — | — | — | — |
| COMMODITY — top-1 / top-3 | — | — | — | — | — | — | — | — | — | — |
| FUTURES — top-1 / top-3 | — | — | — | — | — | — | — | — | — | — |

BOND, COMMODITY and FUTURES have no strategy with n ≥ 30, so no $1,000 / $5,000 result exists for them (top-1/top-3 would be 1–4 trades; shown as `INSUFFICIENT_N` in `results.json`).

### 4.2 Mix across classes (equal weight per bucket)

| Scenario | n | Trades window | WR | PF | $1,000 → | $5,000 → | Return | Fixed-stake $1,000 → | Max DD | Sharpe | CAGR |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIX top-1 × 4 classes (25% each) | 327 | 02-26 → 12-21 | 49.5% | 1.3105 | $1,514.55 | $7,572.75 | +51.46% | $1,528.81 | 56.0% | 0.97 | +66.3% |
| MIX top-3 × 4 classes (12 × 8.33%) | 720 | 02-26 → 12-22 | 48.6% | 1.3038 | $1,309.51 | $6,547.57 | +30.95% | $1,295.98 | 35.4% | 0.97 | +39.0% |
| MIX top-1 × 3 positive classes only | 263 | 02-26 → 12-21 | 52.1% | 1.3263 | $1,703.67 | $8,518.35 | +70.37% | $1,722.93 | 60.2% | 1.08 | +92.0% |
| MIX top-3 × 3 positive classes only | 586 | 02-26 → 12-22 | 52.4% | 1.3644 | $1,459.47 | $7,297.33 | +45.95% | $1,445.15 | 40.3% | 1.14 | +58.9% |

Positive classes = CRYPTO, EQUITY, ETF (FOREX top-1 is negative: −5.3%). The top-3-then-mix variants cut drawdown (56.0% → 35.4%; 60.2% → 40.3%) but also cut the final value; Sharpe is essentially unchanged (~0.97 / 1.08–1.14).

### 4.3 Baselines (not selected strategies)

- **Whole book, all 8,436 sanitized rows compounded sequentially at 100% per trade: $1,000 → <$0.01 (-100.00%, WR 40.0%, PF 0.8352).** One −99% trade wipes out a fully compounded account; this is why the top-strategy results above depend on never trading the bad rows.
- Class-only whole-book baselines ($1,000 →): CRYPTO <$0.01 (-100.0%, n=6357); EQUITY $0.0100 (-100.0%, n=1121); ETF $484.91 (-51.5%, n=619); FOREX $499.50 (-50.0%, n=278); BOND $897.13 (-10.3%, n=44); COMMODITY $971.13 (-2.9%, n=12); FUTURES $916.94 (-8.3%, n=5).

### 4.4 Per-bucket breakdown of the mixes

**MIX top1 all eligible classes** — $1,000 start, 4 buckets of $250.00 each:

| Bucket | n | Trades window | Bucket end value | Return | Sum net |
|---|---:|---|---:|---:|---:|
| CRYPTO · `momentum_breakout` | 129 | 2026-05-10 → 2026-11-05 | $384.21 | +53.68% | +81.06% |
| EQUITY · `donchian-stock-breakout` | 48 | 2026-03-09 → 2026-12-21 | $492.16 | +96.86% | +84.81% |
| ETF · `rs-breakout-scout` | 86 | 2026-02-26 → 2026-12-10 | $401.39 | +60.55% | +51.01% |
| FOREX · `london-breakout-scout` | 64 | 2026-03-11 → 2026-08-10 | $236.80 | -5.28% | -5.36% |

**MIX top3 all eligible classes** — $1,000 start, 12 buckets of $83.33 each:

| Bucket | n | Trades window | Bucket end value | Return | Sum net |
|---|---:|---|---:|---:|---:|
| CRYPTO · `momentum_breakout` | 129 | 2026-05-10 → 2026-11-05 | $128.07 | +53.68% | +81.06% |
| CRYPTO · `prediction_market_consensus` | 79 | 2026-12-14 → 2026-12-22 | $147.78 | +77.33% | +59.30% |
| CRYPTO · `bb-squeeze-breakout-scout` | 33 | 2026-04-19 → 2026-12-03 | $83.57 | +0.29% | +4.57% |
| EQUITY · `donchian-stock-breakout` | 48 | 2026-03-09 → 2026-12-21 | $164.05 | +96.86% | +84.81% |
| EQUITY · `vol-contraction-scout` | 70 | 2026-03-17 → 2026-12-21 | $130.16 | +56.20% | +56.19% |
| EQUITY · `Breakout Momentum` | 38 | 2026-03-19 → 2026-05-11 | $131.97 | +58.36% | +49.69% |
| ETF · `rs-breakout-scout` | 86 | 2026-02-26 → 2026-12-10 | $133.80 | +60.55% | +51.01% |
| ETF · `adx-trend-scout` | 46 | 2026-04-15 → 2026-12-08 | $93.88 | +12.66% | +12.54% |
| ETF · `rsi-divergence-scout` | 57 | 2026-03-17 → 2026-12-17 | $81.32 | -2.42% | +1.46% |
| FOREX · `london-breakout-scout` | 64 | 2026-03-11 → 2026-08-10 | $78.93 | -5.28% | -5.36% |
| FOREX · `Breakout Momentum` | 37 | 2026-03-20 → 2026-05-11 | $70.15 | -15.82% | -16.91% |
| FOREX · `forex_zscore_200d_fade` | 33 | 2026-12-06 → 2026-12-22 | $65.83 | -21.00% | -23.20% |

## 5. Month-end equity path for $1,000 (compounded, daily mark)

| Scenario | 02-28 | 03-31 | 04-30 | 05-31 | 06-30 | 07-31 | 08-31 | 09-30 | 10-31 | 11-30 | 12-31 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CRYPTO — top1 exclusive |  |  |  | 1,087 | 1,087 | 1,087 | 2,314 | 7,554 | 2,580 | 1,537 |  |
| EQUITY — top1 exclusive |  | 1,031 | 1,737 | 2,248 | 1,914 | 1,681 | 1,966 | 1,997 | 2,058 | 1,985 | 1,969 |
| ETF — top1 exclusive | 996 | 996 | 1,327 | 1,585 | 1,523 | 1,469 | 1,352 | 1,379 | 1,562 | 1,624 | 1,606 |
| FOREX — top1 exclusive |  | 986 | 986 | 975 | 956 | 934 | 947 |  |  |  |  |
| CRYPTO — top3 exclusive |  |  | 992 | 1,040 | 995 | 1,071 | 1,498 | 3,303 | 1,593 | 1,199 | 1,438 |
| EQUITY — top3 exclusive |  | 1,360 | 1,507 | 1,788 | 1,709 | 1,646 | 1,733 | 1,656 | 1,660 | 1,612 | 1,705 |
| ETF — top3 exclusive | 999 | 962 | 1,131 | 1,252 | 1,182 | 1,165 | 1,174 | 1,184 | 1,192 | 1,219 | 1,236 |
| FOREX — top3 exclusive |  | 933 | 939 | 939 | 933 | 925 | 930 | 930 | 930 | 930 | 860 |
| MIX top1 all eligible classes | 999 | 1,003 | 1,263 | 1,474 | 1,370 | 1,292 | 1,645 | 2,969 | 1,787 | 1,523 | 1,515 |
| MIX top3 all eligible classes | 1,000 | 1,064 | 1,142 | 1,255 | 1,205 | 1,202 | 1,334 | 1,768 | 1,344 | 1,240 | 1,310 |

Read the CRYPTO top-1 line: $1,000 → ~$7,554 at 2026-09-30 → $1,537 at 2026-11-30 (max drawdown 82.7%). For comparison, EQUITY top-1's worst drawdown is 40.8% and ETF top-1's is 19.1%.

## 6. Walk-forward (out-of-sample): rank before 2026-10-01, trade after it

Training side: 4,950 rows (through 2026-09-30); test side: 3,486 rows (2026-10-01 → 2026-12-22). Strategies ranked on training rows only (n ≥ 30), then traded on test rows only:

| Walk-forward scenario | n | WR | PF | $1,000 → | $5,000 → | Return | Max DD | Sharpe |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| WF CRYPTO — top1 | 33 | 12.1% | 0.1989 | $203.44 | $1,017.21 | -79.66% | 81.5% | -7.07 |
| WF CRYPTO — top3 | 205 | 17.1% | 0.3296 | $378.92 | $1,894.62 | -62.11% | 63.3% | -4.75 |
| WF EQUITY — top1 | 11 | 45.5% | 1.0107 | $985.67 | $4,928.33 | -1.43% | 15.8% | 0.07 |
| WF EQUITY — top3 | 22 | 36.4% | 0.7684 | $954.69 | $4,773.44 | -4.53% | 7.9% | -1.09 |
| WF ETF — top1 | 24 | 58.3% | 1.9054 | $1,164.61 | $5,823.04 | +16.46% | 8.0% | 2.67 |
| WF ETF — top3 | 55 | 45.5% | 1.1765 | $1,032.52 | $5,162.60 | +3.25% | 6.3% | 0.92 |
| WF FOREX — top1 | 0 | — | — | $1,000.00 | $5,000.00 | +0.00% | 0.0% | n/a |
| WF FOREX — top3 | 0 | — | — | $1,000.00 | $5,000.00 | +0.00% | 0.0% | n/a |
| WF MIX top1 (train classes) | 68 | 33.8% | 0.4247 | $838.43 | $4,192.14 | -16.16% | 21.3% | -2.30 |
| WF MIX top3 (train classes) | 282 | 24.1% | 0.4342 | $827.13 | $4,135.64 | -17.29% | 18.7% | -4.30 |

Per-bucket WF detail:

- WF CRYPTO — top1 · CRYPTO `momentum_breakout`: n=33, sum -151.13%, bucket $203.44 → -79.66%
- WF EQUITY — top1 · EQUITY `donchian-stock-breakout`: n=11, sum +0.30%, bucket $985.67 → -1.43%
- WF ETF — top1 · ETF `rs-breakout-scout`: n=24, sum +15.84%, bucket $1,164.61 → +16.46%
- WF FOREX — top1 · FOREX `london-breakout-scout`: n=0, sum +0.00%, bucket $1,000.00 → +0.00%

**Read:** the strategies that were best in Feb–Sep did not stay best in Oct–Dec. CRYPTO `momentum_breakout` (train +232.18% on 96 trades) lost 151.13 %-points on its 33 test trades (−79.7% compounded). ETF `rs-breakout-scout` was the only class leader that kept working (+16.46% on 24 test trades, max DD 8.0%). The mix top-1 went from +51.5% in-sample to −16.2% out-of-sample, and top-3 from +31.0% to −17.3%.

## 7. Findings

1. **If you could pick the best strategy with hindsight, $1,000 would become $1,537–$1,969 in CRYPTO / EQUITY / ETF** (top-1 exclusive; EQUITY best, ETF best risk-adjusted at Sharpe 1.84 / max DD 19.1%), while FOREX top-1 loses money ($947). For $5,000: $7,684–$9,843.
2. **Adding strategies (top-3) reduces drawdown but not proportionally**: EQUITY top-3 max DD 17.3% vs 40.8% for top-1 (final $1,705 vs $1,969); ETF top-3 max DD 9.8% vs 19.1% (final $1,236 vs $1,606); CRYPTO top-3 max DD 68.5% vs 82.7% (final $1,438 vs $1,537). Diversifying across classes (mix top-1) gives $1,515 at 56% max DD — worse risk-adjusted than ETF-only top-3 (Sharpe 0.97 vs 1.41).
3. **The realistic answer is the walk-forward**: the selected leaders did not persist; the mix lost 16–17% after the selection date, and only ETF rs-breakout-scout stayed positive. The audit3 ledger's own gates say the same: 0 PROVEN strategies, all classes WEAK/KILL or insufficient.
4. **Sample size is the binding constraint in 3 of 7 classes**: BOND (44 trades, max strategy n=7), COMMODITY (12, max 4), FUTURES (5, max 5) cannot be ranked honestly. FOREX has 3 eligible strategies and all are negative. Only CRYPTO (10), EQUITY (17) and ETF (6) have enough eligible strategies for a top-3.
5. **The source ledger needs a price sanity check**: 21 rows (0.25%) carry prices that are off by 5–100× (e.g. ETHUSDT entry 59.41 → exit 1,544.26; BNBUSDT entry 5.561 → exit 433.2; SOLUSDT entry 1,565.05). They inflate CRYPTO's published PF from 0.86 to 1.12 and flip its total from −1,447.55% to +1,292.91%. The 9 positive rows all belong to small-n `consensus` strategies and `stocks_rsi2_pullback`; none affects the n≥30 top strategies, but they do affect the class-level headline.

## 8. Reproduce

```bash
cd 02-portfolio-multi-asset/top_strategies_2026-12-22
# input snapshot already committed (3.6 MB); fresh copy:
# curl -sS https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json -o resolved_closed_picks_net.json
python analyze_top_strategies.py     # writes results.json and prints the tables
python render_report.py              # writes this REPORT.md
```

## Appendix A — the 21 rows excluded from ranking/simulation

| Symbol | Class | Strategy | Direction | Entry price | Net PnL | Closed at | Exit reason |
|---|---|---|---|---:|---:|---|---|
| OP-USD | CRYPTO | `unknown` | LONG | 0.186834 | -34.43% | 2026-03-02T05:19:01 | SL hit at $0.122700 (stop was $0.164675) |
| BTCUSDT | CRYPTO | `Mercury2 Fast` | LONG | 228298 | -70.51% | 2026-03-09T08:15:09 | LOST |
| BTCUSDT | CRYPTO | `Mercury2 Fast` | LONG | 276288 | -75.65% | 2026-03-09T08:15:09 | LOST |
| HYPEUSDT | CRYPTO | `strong consensus (alpha_engine, quan_engine)` | LONG | 39.91 | +52.12% | 2026-12-13T12:19:59 | WON |
| BTCUSDT | CRYPTO | `strong consensus (kol_consensus, kimi, genome_legion)` | LONG | 66826.5 | -34.64% | 2026-12-15T06:49:18 | LOST |
| BNBUSDT | CRYPTO | `strong consensus (alpha_engine, kimi)` | LONG | 5.561 | +499.90% | 2026-12-17T05:12:01 | WON |
| BTCUSDT | CRYPTO | `clone_hl_copy_Auros_66M` | LONG | 69982.9 | -35.54% | 2026-12-18T01:13:47 | TIME_EXPIRY |
| BNBUSDT | CRYPTO | `clone_hl_copy_PensionFund_24M` | LONG | 644.09 | -32.14% | 2026-12-18T01:13:47 | TIME_EXPIRY |
| FETUSDT | CRYPTO | `clone_hl_copy_Auros_66M` | LONG | 0.2105 | -56.66% | 2026-12-18T01:13:47 | TIME_EXPIRY |
| METISUSDT | CRYPTO | `clone_hl_copy_ABC_41M` | LONG | 3.13 | -46.40% | 2026-12-18T01:13:47 | TIME_EXPIRY |
| WIFUSDT | CRYPTO | `luxalgo_confluence` | SHORT | 0.1142 | -99.10% | 2026-12-19T00:53:16 | SL_HIT |
| BNBUSDT | CRYPTO | `strong consensus (alpha_engine, kimi)` | LONG | 53.72 | +499.90% | 2026-12-19T22:53:03 | WON |
| ETHUSDT | CRYPTO | `moderate consensus (incubator_fwd, kimi, genome)` | LONG | 60.14 | +499.90% | 2026-12-20T04:37:20 | WON |
| LTCUSDT | CRYPTO | `super consensus (alpha_engine, coinglass_strategies, quan_engine)` | LONG | 10.4815 | +304.28% | 2026-12-20T04:37:20 | WON |
| SOLUSDT | CRYPTO | `moderate consensus (incubator_fwd, kimi, genome)` | LONG | 1565.05 | -96.27% | 2026-12-20T15:36:52 | LOST |
| LTCUSDT | CRYPTO | `strong consensus (coinglass_strategies, quan_engine)` | LONG | 42.39 | +303.53% | 2026-12-20T15:36:52 | LOST |
| ETHUSDT | CRYPTO | `moderate consensus (genome, incubator_fwd, kimi)` | LONG | 59.41 | +499.90% | 2026-12-20T16:53:09 | WON |
| LTCUSDT | CRYPTO | `strong consensus (coinglass_strategies, quan_engine)` | LONG | 174.6 | -75.52% | 2026-12-21T01:04:25 | LOST |
| BTWUSDT | CRYPTO | `funding_rate_arb` | LONG | 3.6033 | -50.23% | 2026-12-21T07:06:25 | SL_HIT_RESOLVED |
| HYPEUSDT | CRYPTO | `super consensus (claude_gainer_st, kimi, luxalgo_filters)` | LONG | 2.268 | +499.90% | 2026-12-21T14:38:39 | WON |
| LLY | CRYPTO | `stocks_rsi2_pullback` | LONG | 339.242 | +288.12% | 2026-12-22T01:52:41 | TP_HIT_REPLAY |

## Appendix B — all eligible strategies (n ≥ 30, sanitized, ranked by cumulative net PnL)

| Class | Strategy | n | Sum net | Mean net | WR | PF | First → last |
|---|---|---:|---:|---:|---:|---:|---|
| CRYPTO | `momentum_breakout` | 129 | +81.06% | +0.628% | 48.1% | 1.18 | 2026-05-10 → 2026-11-05 |
| CRYPTO | `prediction_market_consensus` | 79 | +59.30% | +0.751% | 64.6% | 2.01 | 2026-12-14 → 2026-12-22 |
| CRYPTO | `bb-squeeze-breakout-scout` | 33 | +4.57% | +0.138% | 45.5% | 1.06 | 2026-04-19 → 2026-12-03 |
| CRYPTO | `bollinger-squeeze` | 52 | -1.64% | -0.032% | 46.2% | 0.99 | 2026-02-23 → 2026-12-03 |
| CRYPTO | `funding-rate-reversal` | 30 | -37.49% | -1.250% | 40.0% | 0.70 | 2026-04-01 → 2026-12-20 |
| CRYPTO | `crypto_winners` | 50 | -77.42% | -1.548% | 34.0% | 0.24 | 2026-12-02 → 2026-12-19 |
| CRYPTO | `stochrsi_macd_combo` | 152 | -89.86% | -0.591% | 27.0% | 0.64 | 2026-04-01 → 2026-12-21 |
| CRYPTO | `MomentumEMA` | 73 | -153.28% | -2.100% | 0.0% | 0.00 | 2026-12-22 → 2026-12-22 |
| CRYPTO | `unknown` | 276 | -218.39% | -0.791% | 29.7% | 0.68 | 2026-03-02 → 2026-12-22 |
| CRYPTO | `luxalgo_confluence` | 4811 | -641.47% | -0.133% | 41.2% | 0.91 | 2026-05-27 → 2026-12-22 |
| EQUITY | `donchian-stock-breakout` | 48 | +84.81% | +1.767% | 56.2% | 1.65 | 2026-03-09 → 2026-12-21 |
| EQUITY | `vol-contraction-scout` | 70 | +56.19% | +0.803% | 45.7% | 1.40 | 2026-03-17 → 2026-12-21 |
| EQUITY | `Breakout Momentum` | 38 | +49.69% | +1.308% | 65.8% | 2.04 | 2026-03-19 → 2026-05-11 |
| EQUITY | `rs-breakout-scout` | 55 | +33.92% | +0.617% | 47.3% | 1.42 | 2026-03-12 → 2026-11-27 |
| EQUITY | `Bollinger MR` | 57 | +28.18% | +0.494% | 45.6% | 1.37 | 2026-02-21 → 2026-05-06 |
| EQUITY | `vwap-reversion-scout` | 33 | +21.12% | +0.640% | 48.5% | 1.19 | 2026-03-19 → 2026-12-18 |
| EQUITY | `macd-hidden-div-scout` | 44 | +2.94% | +0.067% | 45.5% | 1.04 | 2026-03-09 → 2026-12-17 |
| EQUITY | `quality-momentum-scout` | 31 | -2.31% | -0.074% | 45.2% | 0.94 | 2026-02-27 → 2026-12-01 |
| EQUITY | `top_gainers_momentum` | 33 | -2.37% | -0.072% | 9.1% | 0.88 | 2026-04-17 → 2026-12-22 |
| EQUITY | `Classic Momentum` | 46 | -16.19% | -0.352% | 41.3% | 0.85 | 2026-02-17 → 2026-05-22 |
| EQUITY | `quality-minus-junk` | 57 | -19.35% | -0.340% | 49.1% | 0.78 | 2026-02-21 → 2026-12-17 |
| EQUITY | `adx-trend-scout` | 53 | -20.25% | -0.382% | 43.4% | 0.85 | 2026-03-24 → 2026-12-15 |
| EQUITY | `momentum-factor` | 85 | -27.83% | -0.327% | 44.7% | 0.85 | 2026-03-13 → 2026-12-22 |
| EQUITY | `price-accel-scout` | 45 | -36.48% | -0.811% | 33.3% | 0.70 | 2026-03-19 → 2026-12-22 |
| EQUITY | `stoch-rsi-scout` | 49 | -43.80% | -0.894% | 44.9% | 0.59 | 2026-03-12 → 2026-12-17 |
| EQUITY | `rsi-divergence-scout` | 45 | -73.27% | -1.628% | 37.8% | 0.48 | 2026-03-09 → 2026-12-21 |
| EQUITY | `penny_stock_picks` | 81 | -975.06% | -12.038% | 7.4% | 0.16 | 2026-12-16 → 2026-12-22 |
| ETF | `rs-breakout-scout` | 86 | +51.01% | +0.593% | 55.8% | 1.62 | 2026-02-26 → 2026-12-10 |
| ETF | `adx-trend-scout` | 46 | +12.54% | +0.273% | 52.2% | 1.45 | 2026-04-15 → 2026-12-08 |
| ETF | `rsi-divergence-scout` | 57 | +1.46% | +0.026% | 40.4% | 1.02 | 2026-03-17 → 2026-12-17 |
| ETF | `momentum-factor` | 34 | -0.33% | -0.010% | 50.0% | 0.99 | 2026-03-12 → 2026-11-18 |
| ETF | `intermarket-flow-scout` | 110 | -8.39% | -0.076% | 44.5% | 0.93 | 2026-03-12 → 2026-12-10 |
| ETF | `quality-minus-junk` | 42 | -9.68% | -0.230% | 33.3% | 0.80 | 2026-02-26 → 2026-10-22 |
| FOREX | `london-breakout-scout` | 64 | -5.36% | -0.084% | 39.1% | 0.67 | 2026-03-11 → 2026-08-10 |
| FOREX | `Breakout Momentum` | 37 | -16.91% | -0.457% | 40.5% | 0.40 | 2026-03-20 → 2026-05-11 |
| FOREX | `forex_zscore_200d_fade` | 33 | -23.20% | -0.703% | 9.1% | 0.07 | 2026-12-06 → 2026-12-22 |

## 9. Peer review (2026-12-22)

Four external models (DeepSeek, Qwen, Inception Mercury 3, Xiaomi MiMo) reviewed this report, its method and its selected strategies on 2026-12-22. Their verdicts, optimisations, research-backed alternatives and kill tests, plus my verification of their claims and one correction it triggered, are in [`PEER_REVIEW.md`](PEER_REVIEW.md). The review also re-verified freebuff's sibling report (`updates/2026-12-22-top-strategy-portfolio-sim.md`, Strategy Hub ledger): every published number reproduces (global top-1 $1,793.28, top-3 $1,469.63, blend $1,623.83, 29 sleeves $1,455.59).

Remediation (2026-12-22 16:10 EST): [`REMEDIATION.md`](REMEDIATION.md) implements the review's next steps — 0/36 eligible strategies pass t >= 3.0 + >= 30 trading days + >= 6 months, DSR >= 0.95 is 0/36, PBO 41.7%, White RC p 0.476, block-bootstrap CIs, SPY/BTC alpha, 3-fold walk-forward (MIX top-1 -33.5%, ETF top-1 +5.4%), and research-backed rules on raw OHLCV bars (TSMOM, XSMOM top-3, 10m SMA). Numbers in `remediation_results.json`.

