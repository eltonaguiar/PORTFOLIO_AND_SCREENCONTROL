TOP STRATEGIES PER ASSET CLASS — $1,000 / $5,000 scenarios (Strategy Hub ledger, 2024-01-01 to 2026-12-22)

SOURCE & METHOD
- Source: Strategy Hub published files (docs/strategy_hub/strategies_hub.json, strategies.json, all_trades.json), snapshot 2026-12-22 19:10 UTC. Cross-checked with the two Google Sheets (Per-Asset-Class Plan Tracker, Trading Edge Tracker) and TradingCompetitionFrameworks.
- Read this with the sibling note notes/omp-tcf-top-strategies-per-class-20261222: that one replays fresh TCF entries on a short ~205-day clock (top1/top3 about -1%). This note uses the Strategy Hub 3-year closed-trade ledger. Both are paper/backtest only.
- Window: 2024-01-01..2026-12-22. Trades opened before 2024 excluded. Returns are net of modelled costs stored in the ledger.
- Selection: active status (not ELIMINATED/QUARANTINED/RETIRED/BLOCKED_ON_DATA), not buyhold, n>=20, not flagged IMPLAUSIBLE. Rank by annualized excess return (leaderboard excess_pct, else excess/ann). Top 1 and top 3 per class; equal weight. PENNY has only 2 eligible rows.
- Capital: equal weight across open legs each day; each trade's net % spread evenly over holding days; daily compounding (hub class_capital_book convention). Global mixes: equal weight per class, equal weight per strategy inside class, rebalanced daily.
- Metrics: $1k/$5k end value, total return, CAGR, max drawdown (daily closes), Sharpe from 36 monthly returns annualized x sqrt(12) (rf=0).

GLOBAL MIXES (all 10 classes)
- Top 1 per class (equal class weight): $1,000 -> $1,793; $5,000 -> $8,966; return +79.3%; CAGR +21.7%; maxDD -10.6%; Sharpe 1.32; 739 trades.
- Top 3 per class (class-equal then strategy-equal): $1,000 -> $1,470; $5,000 -> $7,348; return +47.0%; CAGR +13.8%; maxDD -8.2%; Sharpe 1.25; 1,929 trades.
- 50/50 blend top1 + top3: $1,000 -> $1,624; $5,000 -> $8,119; return +62.4%; CAGR +17.7%; maxDD -9.2%; Sharpe 1.31.
- Top 3 equal per strategy (29 sleeves): $1,000 -> $1,456; $5,000 -> $7,278; maxDD -6.3%; Sharpe 1.20.

PER CLASS — top 1 alone / top 3 equal-weight mix
(asset: top1 and top3: $1k, $5k, total return, CAGR, maxDD, Sharpe)
- BOND (BD-CREDIT-SPREAD-V2; + BOND_TLT_TREND, BOND_TLT_RSI):
  top1: $1,003, $5,014, +0.3%, +0.1%, -4.2%, 0.05
  top3: $954, $4,771, -4.6%, -1.6%, -5.4%, -1.07
- COMMODITY (HERMES-N03; + HERMES-03, HRV-COM-1):
  top1: $1,645, $8,225, +64.5%, +18.2%, -16.0%, 1.29
  top3: $1,628, $8,138, +62.8%, +17.8%, -10.3%, 1.68
- CRYPTO (KYT-02; + KYT-01, KYT-03):
  top1: $896, $4,479, -10.4%, -3.6%, -45.8%, 0.05
  top3: $979, $4,896, -2.1%, -0.7%, -45.4%, 0.12
- EQUITY (EQ-03; + HRV-EQU-1, HEN-TAC-EQ-MOM12):
  top1: $1,631, $8,153, +63.1%, +17.9%, -19.7%, 1.01
  top3: $1,677, $8,384, +67.7%, +19.0%, -20.1%, 1.24
- ETF (HRV-ETF-1; + ETF-SWEEP-1, HEN-ETF_MOM_126_21_42):
  top1: $1,751, $8,757, +75.1%, +20.7%, -1.6%, 4.41
  top3: $1,590, $7,951, +59.0%, +16.9%, -3.3%, 3.25
- FOREX (HERMES-02; + HEN-Z_FADE_200_09_VIX25, FX-07):
  top1: $1,097, $5,487, +9.7%, +3.2%, -1.1%, 1.59
  top3: $1,088, $5,438, +8.8%, +2.9%, -1.3%, 1.86
- FUTURES (HERMES-N04; + HRV-FUT-1, FU-06-V1):
  top1: $2,222, $11,109, +122.2%, +30.8%, -18.7%, 1.11
  top3: $2,229, $11,147, +122.9%, +31.0%, -14.1%, 1.38
- MEMECOIN (HRV-MEM-1; + HERMES-N05, MC-08):
  top1: $6,497, $32,485, +549.7%, +87.6%, -49.6%, 0.79
  top3: $1,888, $9,442, +88.8%, +23.8%, -39.0%, 0.52
- OPTIONS (OPTIONS_VXX_CONTANGO_TREND; + HRV-OPT-1, HERMES-N06):
  top1: $1,420, $7,101, +42.0%, +12.5%, -45.7%, 0.49
  top3: $1,216, $6,078, +21.6%, +6.8%, -44.3%, 0.36
- PENNY (PC-11; + PC-09):
  top1: $2,888, $14,439, +188.8%, +42.9%, -75.8%, 0.78
  top3: $1,917, $9,585, +91.7%, +24.5%, -49.7%, 0.77

KEY READINGS
- No proven edge: sheets and Strategy Hub say 0/10 classes money-ready; all rows are backtest replays, no live capital.
- Top crypto rows CRYPTO_BB_BREAKOUT (401.6% ann), R3-MIMO (344.4%), HERMES-N02 (255.7%) are flagged IMPLAUSIBLE and excluded. Remaining crypto top3 are flagged SHORT_WINDOW and lose money over the window.
- Mixing top3 did not beat top1 globally here ($1,470 vs $1,793), but it cut max drawdown (-8.2% vs -10.6%). In COMMODITY, EQUITY, FUTURES and FOREX top3 had similar/better return and/or lower drawdown. MEMECOIN top1 is high return but ~50% drawdown; PENNY ~76%.
- Selected rows carry SHORT_WINDOW/OOS_WEAK flags; several are OBSERVE/ACCUMULATING, not promoted. BOND_TLT_TREND has only 3 window trades — thin.
- Local report: updates/2026-12-22-top-strategy-portfolio-sim.md
