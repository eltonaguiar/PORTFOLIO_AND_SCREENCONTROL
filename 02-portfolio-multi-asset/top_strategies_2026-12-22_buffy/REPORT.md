# Top strategy portfolio simulation — $1,000 and $5,000, per asset class and global mixes

**Author:** buffy (freebuff / gx10)  
**Date:** 2026-12-22 UTC  
**Status:** paper/backtest only. Not investment advice. This is a hypothetical replay of closed-trade ledgers, not forward performance.

## Bottom line

- **Global top-1 mix (equal weight across 10 classes):** $1,000 → **$1,793**, $5,000 → **$8,966**; max drawdown **-10.6%**; monthly Sharpe **1.32**.
- **Global top-3 mix (equal weight by class, then equal weight inside each class):** $1,000 → **$1,470**, $5,000 → **$7,348**; max drawdown **-8.2%**; monthly Sharpe **1.25**.
- **50/50 blend of global top-1 and top-3 mixes:** $1,000 → **$1,624**, $5,000 → **$8,119**; max drawdown **-9.2%**; monthly Sharpe **1.31**.

**Reality check:** the tracker sheets and Strategy Hub say **0/10 asset classes are money-ready**. Every row below is a backtest replay with modelled costs, no live capital. Crypto is the weakest in this window; memecoin and futures are concentrated and high-drawdown; several top strategies carry SHORT_WINDOW or OOS_WEAK flags.

## What was measured

- **Source:** Strategy Hub published data (`docs/strategy_hub/strategies_hub.json`, `strategies.json`, `all_trades.json`), snapshot **2026-12-22 19:10 UTC**, from the findtorontoevents.ca/audit pages. Cross-checked against the two Google Sheets (Per-Asset-Class Plan Tracker, Trading Edge Tracker) and `TradingCompetitionFrameworks`.
- **Why this source:** it is the only one with trade-level entry/exit dates and net returns over several years, which is required to build equity, drawdown, and Sharpe. The Google Sheets are verdict trackers; TradingCompetitionFrameworks seasons are fresh/short (OMS-1, XM-1, FUT-1 opened 2026-12-22).
- **Window:** **2024-01-01 to 2026-12-22** for every strategy and mix. Trades opened before 2024 are excluded. Returns are net of the modelled cost already stored in each trade row.
- **Strategy selection:** eligible = active status (not ELIMINATED / QUARANTINED / RETIRED / BLOCKED_ON_DATA), not buy-and-hold baseline, at least 20 closed trades, and not flagged IMPLAUSIBLE by the hub leaderboard. Rank by annualized excess return over the class benchmark when the leaderboard gives it; otherwise by annualized return. Take rank 1 and ranks 1–3 per class.
- **Capital model:** equal-weight across legs open on each day; each trade’s net % is spread evenly over its holding days; daily compounding (same convention as Strategy Hub `class_capital_book`). Mixes split capital equally across classes and, inside each class, equally across selected strategies; weights are rebalanced daily.
- **Returns:** all entries show end value from $1,000 and $5,000, total return, CAGR (annualized), max drawdown from daily closes, and Sharpe annualized from 36 monthly returns (risk-free rate 0).

## Per asset class: top strategy alone vs top-3 mix

| Asset class | Line-up | Trades in window | $1,000 ends at | $5,000 ends at | Total return | CAGR | Max DD | Sharpe (monthly, ann.) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| BOND | Top 1 only | 17 | $1,003 | $5,014 | +0.3% | +0.1% | -4.2% | 0.05 |
| BOND | Top 3 equal-weight mix | 41 | $954 | $4,771 | -4.6% | -1.6% | -5.4% | -1.07 |
| BOND | 50/50 top-1 + top-3 blend | 58 | $978 | $4,891 | -2.2% | -0.7% | -4.2% | -0.41 |
| COMMODITY | Top 1 only | 74 | $1,645 | $8,225 | +64.5% | +18.2% | -16.0% | 1.29 |
| COMMODITY | Top 3 equal-weight mix | 164 | $1,628 | $8,138 | +62.8% | +17.8% | -10.3% | 1.68 |
| COMMODITY | 50/50 top-1 + top-3 blend | 238 | $1,636 | $8,182 | +63.6% | +18.0% | -12.0% | 1.51 |
| CRYPTO | Top 1 only | 78 | $896 | $4,479 | -10.4% | -3.6% | -45.8% | 0.05 |
| CRYPTO | Top 3 equal-weight mix | 225 | $979 | $4,896 | -2.1% | -0.7% | -45.4% | 0.12 |
| CRYPTO | 50/50 top-1 + top-3 blend | 303 | $938 | $4,692 | -6.2% | -2.1% | -45.5% | 0.09 |
| EQUITY | Top 1 only | 119 | $1,631 | $8,153 | +63.1% | +17.9% | -19.7% | 1.01 |
| EQUITY | Top 3 equal-weight mix | 275 | $1,677 | $8,384 | +67.7% | +19.0% | -20.1% | 1.24 |
| EQUITY | 50/50 top-1 + top-3 blend | 394 | $1,654 | $8,271 | +65.4% | +18.4% | -18.5% | 1.17 |
| ETF | Top 1 only | 87 | $1,751 | $8,757 | +75.1% | +20.7% | -1.6% | 4.41 |
| ETF | Top 3 equal-weight mix | 288 | $1,590 | $7,951 | +59.0% | +16.9% | -3.3% | 3.25 |
| ETF | 50/50 top-1 + top-3 blend | 375 | $1,669 | $8,344 | +66.9% | +18.8% | -2.5% | 3.91 |
| FOREX | Top 1 only | 86 | $1,097 | $5,487 | +9.7% | +3.2% | -1.1% | 1.59 |
| FOREX | Top 3 equal-weight mix | 258 | $1,088 | $5,438 | +8.8% | +2.9% | -1.3% | 1.86 |
| FOREX | 50/50 top-1 + top-3 blend | 344 | $1,093 | $5,463 | +9.3% | +3.0% | -0.6% | 2.01 |
| FUTURES | Top 1 only | 65 | $2,222 | $11,109 | +122.2% | +30.8% | -18.7% | 1.11 |
| FUTURES | Top 3 equal-weight mix | 203 | $2,229 | $11,147 | +122.9% | +31.0% | -14.1% | 1.38 |
| FUTURES | 50/50 top-1 + top-3 blend | 268 | $2,227 | $11,137 | +122.7% | +30.9% | -13.2% | 1.28 |
| MEMECOIN | Top 1 only | 48 | $6,497 | $32,485 | +549.7% | +87.6% | -49.6% | 0.79 |
| MEMECOIN | Top 3 equal-weight mix | 163 | $1,888 | $9,442 | +88.8% | +23.8% | -39.0% | 0.52 |
| MEMECOIN | 50/50 top-1 + top-3 blend | 211 | $3,559 | $17,795 | +255.9% | +53.3% | -41.3% | 0.69 |
| OPTIONS | Top 1 only | 57 | $1,420 | $7,101 | +42.0% | +12.5% | -45.7% | 0.49 |
| OPTIONS | Top 3 equal-weight mix | 163 | $1,216 | $6,078 | +21.6% | +6.8% | -44.3% | 0.36 |
| OPTIONS | 50/50 top-1 + top-3 blend | 220 | $1,315 | $6,577 | +31.5% | +9.7% | -44.8% | 0.43 |
| PENNY | Top 1 only | 108 | $2,888 | $14,439 | +188.8% | +42.9% | -75.8% | 0.78 |
| PENNY | Top 3 equal-weight mix | 149 | $1,917 | $9,585 | +91.7% | +24.5% | -49.7% | 0.77 |
| PENNY | 50/50 top-1 + top-3 blend | 257 | $2,361 | $11,803 | +136.1% | +33.5% | -64.4% | 0.76 |

Note: PENNY has only 2 eligible active non-implausible strategies, so its top-3 mix uses 2 equal-weighted sleeves. BOND_TLT_TREND has only 3 trades in the window; treat that class result as thin.

## Global mixes across all 10 classes

| Global line-up | Trades | $1,000 ends at | $5,000 ends at | Total return | CAGR | Max DD | Sharpe (monthly, ann.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Top 1 per class, equal weight across 10 classes | 739 | $1,793 | $8,966 | +79.3% | +21.7% | -10.6% | 1.32 |
| Top 3 per class, class-equal then strategy-equal | 1929 | $1,470 | $7,348 | +47.0% | +13.8% | -8.2% | 1.25 |
| 50/50 blend of the two above | 2668 | $1,624 | $8,119 | +62.4% | +17.7% | -9.2% | 1.31 |
| Top 3 per class, equal weight per strategy (29 sleeves) | 1929 | $1,456 | $7,278 | +45.6% | +13.5% | -6.3% | 1.20 |

## Selected strategies

- **BOND:** `BD-CREDIT-SPREAD-V2` (bond_credit_spread_mean_reversion_v2; status OBSERVE; 17 window trades / 72 total); `BOND_TLT_TREND` (Bond Tlt Trend; status ACCUMULATING; 3 window trades / 21 total); `BOND_TLT_RSI` (Bond Tlt Rsi; status ACCUMULATING; 21 window trades / 160 total)
- **COMMODITY:** `HERMES-N03` (sma200_trend_h60_3atr; status ACCUMULATING; 74 window trades / 637 total); `HERMES-03` (commodity_momentum; status ACCUMULATING; 30 window trades / 30 total); `HRV-COM-1` (sma200_trend_h90_2.5atr; status ACCUMULATING; 60 window trades / 289 total)
- **CRYPTO:** `KYT-02` (donchian20_h10; status CANDIDATE; 78 window trades / 273 total); `KYT-01` (keltner_up_h10; status CANDIDATE; 75 window trades / 289 total); `KYT-03` (bb_break_up_h10; status CANDIDATE; 72 window trades / 246 total)
- **EQUITY:** `EQ-03` (post_earnings_drift; status ACCUMULATING; 119 window trades / 211 total); `HRV-EQU-1` (vol_squeeze_trend q0.20 h30; status CANDIDATE; 45 window trades / 233 total); `HEN-TAC-EQ-MOM12` (ta_candle_mom_12_1_h20_eq; status CANDIDATE; 111 window trades / 1191 total)
- **ETF:** `HRV-ETF-1` (top3_mom126_skip21_hold84 + SPY>200dSMA regime filter; status CANDIDATE; 87 window trades / 417 total); `ETF-SWEEP-1` (top3_mom126_skip21_hold42; status CANDIDATE; 102 window trades / 768 total); `HEN-ETF_MOM_126_21_42` (etf_momentum_top3_mom126_skip21_hold42; status ACCUMULATING; 99 window trades / 372 total)
- **FOREX:** `HERMES-02` (forex_zscore_200d_fade; status OBSERVE; 86 window trades / 86 total); `HEN-Z_FADE_200_09_VIX25` (z_fade_vix25_filter; status ACCUMULATING; 64 window trades / 144 total); `FX-07` (rate_differential_momentum; status ACCUMULATING; 108 window trades / 166 total)
- **FUTURES:** `HERMES-N04` (donchian20_breakout_h40_2atr; status OBSERVE; 65 window trades / 625 total); `HRV-FUT-1` (donchian40_breakout_h40_2.5atr; status ACCUMULATING; 47 window trades / 218 total); `FU-06-V1` (trend_vol_filter_optimized; status ACCUMULATING; 91 window trades / 151 total)
- **MEMECOIN:** `HRV-MEM-1` (doge_sma50_trend_h10_2atr; status OBSERVE; 48 window trades / 164 total); `HERMES-N05` (doge_btc_ratio_lb10; status OBSERVE; 42 window trades / 126 total); `MC-08` (death_spiral_short; status ACCUMULATING; 73 window trades / 162 total)
- **OPTIONS:** `OPTIONS_VXX_CONTANGO_TREND` (Short VXX only when VIX < VIX3M (contango) and VXX below its 20-day SMA; 10-day hold; status OBSERVE; 57 window trades / 136 total); `HRV-OPT-1` (short_VXX_contango_vixfall10_h10; status ACCUMULATING; 42 window trades / 136 total); `HERMES-N06` (vxx_short_contango_h10; status ACCUMULATING; 64 window trades / 195 total)
- **PENNY:** `PC-11` (Cheap oversold-uptrend pullback: $1-2 band, RSI<50, 10d hold; status OBSERVE; 108 window trades / 293 total); `PC-09` (January microcap effect via sub-$3 proxy (fixed); status CANDIDATE; 41 window trades / 154 total)

## Caveats and cross-checks

- **No proven edge.** Both Google Sheets say 0/10 money-ready. Strategy Hub says money_ready=false. The results are backtest ledger replays.
- **Top crypto rows excluded as IMPLAUSIBLE.** The hub leaderboard flags `CRYPTO_BB_BREAKOUT` (401.6% ann.), `R3-MIMO` (344.4%), and `HERMES-N02` (255.7%) as IMPLAUSIBLE. Including them would produce much larger but not credible numbers.
- **Flags on selected rows:** the CRYPTO top 3, EQUITY top 2, and MEMECOIN top 1 carry SHORT_WINDOW; several rows are OBSERVE/ACCUMULATING or OOS_WEAK. Read rankings as leads, not proof.
- **Different from the 205-day TCF replay.** The sibling COMS note `notes/omp-tcf-top-strategies-per-class-20261222` simulates fresh TradingCompetitionFrameworks entries over a short shared clock and gets about -1% for top-1 and top-3. This note uses the longer Strategy Hub ledger (2024–2026). Both are paper/backtest; the time window and universe differ.
- **Method limits:** linear accrual of each trade’s net % over holding days smooths daily returns, so monthly Sharpe is more meaningful than daily Sharpe. No borrow, capacity, funding, or correlation stress beyond what the ledger models. Drawdown is path-dependent on the daily equal-weight book.
- **Reproduce:** calculations are from `docs/strategy_hub/*` with `simulate.py` in this folder; `results.json` holds every number. This is an independent in-sample view. It differs from the sibling Hermes report (`../top_strategies_2026-12-22/REPORT.md`) because that report uses the audit3 canonical closed-pick ledger (2026-02-17 to 2026-12-22, n>=30 gate) and includes a walk-forward check that turns negative; this report uses the Strategy Hub trade ledger (2024-01-01 to 2026-12-22, active non-implausible strategies, n>=20) and is in-sample only.
