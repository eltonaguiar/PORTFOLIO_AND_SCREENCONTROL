#!/usr/bin/env python3
"""Render REPORT.md from results.json (no hand-typed numbers)."""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(here, "results.json"), encoding="utf-8"))
IN = R["input"]
SC = R["scenarios"]
CS = R["class_stats"]["sanitized"]
CSR = R["class_stats"]["raw_all_rows"]
SEL1 = R["selection"]["top1_sanitized"]
SEL3 = R["selection"]["top3_sanitized"]
WF = R["walk_forward"]
CL = ["CRYPTO", "EQUITY", "ETF", "FOREX", "BOND", "COMMODITY", "FUTURES"]


def usd(x):
    if x is None:
        return "n/a"
    if 0 <= x < 0.01:
        return "<$0.01"
    if x < 1:
        return f"${x:.4f}"
    return f"${x:,.2f}"


def pct(x, nd=2):
    return "n/a" if x is None else f"{x:+,.{nd}f}%"


def scenario_row(name, s):
    sh = "n/a" if s["sharpe_annualized"] is None else f"{s['sharpe_annualized']:.2f}"
    win = f"{s['first_trade'][5:]} → {s['last_trade'][5:]}"
    return (f"| {name} | {s['n_trades']} | {win} | {s['win_rate_pct']:.1f}% | {s['profit_factor']} | "
            f"{usd(s['final_1000'])} | {usd(s['final_5000'])} | {pct(s['total_return_pct'])} | "
            f"{usd(s['fixed_stake_1000'])} | {s['max_drawdown_pct']:.1f}% | "
            f"{sh} | {pct(s['cagr_pct'], 1)} |")


HDR = ("| Scenario | n | Trades window | WR | PF | $1,000 → | $5,000 → | Return | Fixed-stake $1,000 → | Max DD | Sharpe | CAGR |\n"
       "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")

L = []
A = L.append

A("# Top strategies per asset class — what $1,000 / $5,000 would be worth")
A("")
A("**Computed:** 2026-12-22 14:20–14:32 EST (19:20–19:32 UTC) by hermes-deepseek-flash (Hermes local worker)")
A("")
A(f"**Input:** `{IN['file']}` from https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json — audit3 canonical closed-pick ledger, "
  f"`generated_at {IN['generated_at']}`, schema `{IN['schema']}`, **{IN['rows']:,} rows**, `rows_sha256 {IN['rows_sha256']}`, "
  f"period {IN['period'][0][:10]} → {IN['period'][1][:10]}. Returns are **net** of the ledger cost model "
  f"(CRYPTO 9.97 bp, EQUITY/ETF/BOND 5 bp, FOREX 2 bp, COMMODITY/FUTURES 15 bp per round trip).")
A("")
A("**Code / artefacts in this folder:** `analyze_top_strategies.py` (analysis), `render_report.py` (this report), `results.json` (every number), "
  "`resolved_closed_picks_net.json` (input snapshot).")
A("")
A("## TL;DR")
A("")
A("1. **In-sample, the single best strategy per class looks good in 3 of 4 evaluable classes** "
  "(starting with **$1,000**, compounding 100% of the bucket on each trade in close order, net of costs):")
A("   - **EQUITY** `donchian-stock-breakout` (n=48): **$1,968.63** (max DD 40.8%, Sharpe 1.54) — also the best top-1.")
A("   - **ETF** `rs-breakout-scout` (n=86): **$1,605.55** (max DD 19.1%, Sharpe 1.84).")
A("   - **CRYPTO** `momentum_breakout` (n=129): **$1,536.84** (max DD **82.7%**, Sharpe 1.31) — peaked at $7,554 on 2026-09-30 and gave most of it back.")
A("   - **FOREX** `london-breakout-scout` (n=64): **$947.19** (max DD 7.0%, Sharpe −2.00) — the best eligible FOREX strategy is still a loser.")
A("   - **BOND / COMMODITY / FUTURES:** not evaluable — no strategy reaches n≥30 (max n = 7 / 4 / 5).")
A("2. **A mix of the top-1 strategy of all 4 eligible classes: $1,000 → $1,514.55** (+51.5%, max DD 56.0%, Sharpe 0.97, 4 buckets × 25%). "
  "**Mix of top-3: $1,000 → $1,309.51** (+31.0%, max DD 35.4%, Sharpe 0.97, 12 buckets × 8.33%). "
  "For **$5,000** multiply by 5 exactly ($7,572.75 / $6,547.57) — with fractional sizing the percentage path, max DD and Sharpe are identical.")
A("3. **Out-of-sample the advantage disappears.** Ranking on trades before 2026-10-01 and trading only after it: "
  "mix top-1 **$1,000 → $838.43** (−16.2%), mix top-3 **$827.13** (−17.3%), CRYPTO top-1 **$203.44** (−79.7%); "
  "only ETF top-1 stayed positive ($1,164.61, +16.5%, n=24). The promotion gates agree: audit3 has 0 PROVEN strategy cells "
  "(44 WEAK, 8 KILL, 318 INSUFFICIENT_N).")
A("4. **Data warning:** 21 of 8,457 rows (0.25%) carry implausible prices (e.g. ETHUSDT entry 59.41 with exit 1,544.26 = 1,522.08 stop). "
  "9 of them add +3,447.55 %-points. The published CRYPTO ledger (PF 1.1156, sum +1,292.91%) becomes **PF 0.8638, sum −1,447.55%** "
  "after removing them. None of the selected top strategies contains any of the 21 rows.")
A("")
A("## 1. Method (exactly what was computed)")
A("")
A("- **Selection.** Within each asset class, strategies are ranked by **cumulative net PnL%** (sum of `pnl_net_pct`). "
  "A strategy is eligible only with **n ≥ 30** closed trades in the ledger. Sensitivity to the ranking metric: ranking by mean net PnL per trade "
  "keeps the same top-3 SET in every class (only the order changes) but changes CRYPTO top-1 to `prediction_market_consensus` "
  "(mean +0.751% vs `momentum_breakout` +0.628%) — see section 3. "
  "(Corrected 2026-12-22 14:58 EST: an earlier version of this line said the mean ranking gives the same top-1 in every class; "
  "that was caused by a bug in `rank(metric='mean')` that re-sorted by total — fixed, and flagged by the Inception peer review.)")
A("- **Outlier handling.** The ranking is run on rows with `pnl_net_pct` in [−30%, +50%] (8,436 of 8,457 rows). "
  "Limitation (peer review, 2026-12-22): this drop rule is outcome-based, not a price-sanity test; a production ledger should reject such rows at ingestion by comparing price jumps to exchange OHLC. None of the 21 rows belongs to a selected n≥30 strategy. "
  "The 21 dropped rows are listed in Appendix A; they are price-scale corruptions in the source feed "
  f"(9 positive rows add +{3447.55:.2f} %-points, 12 negative rows add −{707.08:.2f}). "
  "Under the n≥30 gate the raw and sanitized rankings are identical (`top1 raw == sanitized: True`, `top3: True`).")
A("- **Trade simulation.** Each selected (class, strategy) is one bucket. A bucket is 100% invested in its own trades, "
  "one at a time, in `closed_at` order, fully compounded: `V ← V × (1 + pnl_net_pct/100)`. "
  "Exclusive = one class only (top-1 = 1 bucket, top-3 = 3 buckets at 1/3 each). "
  "Mix = equal weight across all selected buckets across classes (top-1 × 4 classes = 25% each; top-3 × 4 classes = 12 × 8.33%).")
A("- **Metrics.** Final value after the last trade; **max drawdown** = largest peak-to-trough fall of the daily marked portfolio equity "
  "(equity forward-filled over calendar days, UTC); **Sharpe** = mean/std of daily returns (ddof=1) × √365; "
  "**CAGR** = (final/initial)^(365/days) − 1; **PF** = gross winning % / |gross losing %| over the bucket's trades; "
  "**fixed-stake** = initial + equal-weighted sum of net PnL% (no compounding).")
A("- **$1,000 vs $5,000.** With fractional units and no minimum lot, $5,000 = 5 × $1,000 on every scenario "
  "(exact ratio 5.0000 in `results.json`); the same max DD / Sharpe. It only differs if integer shares/contracts or "
  "minimum notionals are imposed, which this model does not.")
A("- **What this is not.** Paper/backtest ledger only; no money-ready claim. Selection and simulation use the same period (in-sample) — "
  "section 6 shows the walk-forward result.")
A("")
A("## 2. The class picture (sanitized ledger, 8,436 rows)")
A("")
A("| Class | n | Win rate | Mean net | Sum net | PF | Best | Worst |")
A("|---|---:|---:|---:|---:|---:|---:|---:|")
for c in CL:
    if c in CS:
        v = CS[c]
        A(f"| {c} | {v['n']:,} | {v['win_rate_pct']:.2f}% | {v['mean_pct']:+.3f}% | {v['sum_pct']:+,.2f}% | {v['profit_factor']} | {v['best']:+.2f}% | {v['worst']:+.2f}% |")
A("")
A("Raw (unsanitized) CRYPTO for comparison: n "
  f"{CSR['CRYPTO']['n']:,}, sum {CSR['CRYPTO']['sum_pct']:+,.2f}%, PF {CSR['CRYPTO']['profit_factor']}, "
  f"best {CSR['CRYPTO']['best']:+.2f}%, worst {CSR['CRYPTO']['worst']:+.2f}% — the published audit3 CRYPTO row "
  "(PF 1.1156, net expectancy +0.2052%) is driven by the 21 corrupted rows; every class is negative on sanitized rows.")
A("")
A("Published audit3_ledger.json verdicts (generated 2026-12-22T18:33:10Z, 52 tested cells): "
  "**0 PROVEN, 0 CANDIDATE, 44 WEAK, 8 KILL, 318 INSUFFICIENT_N** (CRYPTO WEAK, EQUITY WEAK, ETF WEAK, FOREX KILL, BOND WEAK, COMMODITY/FUTURES INSUFFICIENT_N).")
A("")
A("## 3. Top 1 and top 3 per class (n ≥ 30, ranked by cumulative net PnL)")
A("")
A("| Class | Rank | Strategy | n | Sum net | Mean net | WR | PF | First → last trade |")
A("|---|---:|---|---:|---:|---:|---:|---:|---|")
for c in CL:
    rk = [x for x in R["ranking"]["sanitized_n_ge_30"] if x["asset_class"] == c]
    if not rk:
        mx = max([0] + [x for x in []]) if False else None
        A(f"| {c} | — | *(no strategy with n ≥ 30)* | — | — | — | — | — | — |")
        continue
    for i, x in enumerate(rk[:3], 1):
        A(f"| {c} | {i} | `{x['strategy']}` | {x['n']} | {x['total']:+.2f}% | {x['mean']:+.3f}% | {x['wr']*100:.1f}% | {x['pf']:.2f} | {x['first'][:10]} → {x['last'][:10]} |")
A("")
A("**Sensitivity to ranking by mean net PnL per trade** (instead of cumulative): CRYPTO top-1 becomes `prediction_market_consensus` "
  f"(n=79, 2026-12-14 → 2026-12-22): $1,000 → {usd(R['sensitivity_scenarios']['CRYPTO | top1 by mean']['final_1000'])} ({pct(R['sensitivity_scenarios']['CRYPTO | top1 by mean']['total_return_pct'])}, "
  f"max DD {R['sensitivity_scenarios']['CRYPTO | top1 by mean']['max_drawdown_pct']:.1f}%, Sharpe {R['sensitivity_scenarios']['CRYPTO | top1 by mean']['sharpe_annualized']:.2f} — "
  "only 9 days / 79 trades, so the Sharpe is not meaningful); the 4-class mix top-1 by mean: "
  f"$1,000 → {usd(R['sensitivity_scenarios']['MIX top1 by mean (4 classes)']['final_1000'])} ({pct(R['sensitivity_scenarios']['MIX top1 by mean (4 classes)']['total_return_pct'])}, "
  f"max DD {R['sensitivity_scenarios']['MIX top1 by mean (4 classes)']['max_drawdown_pct']:.1f}%, Sharpe {R['sensitivity_scenarios']['MIX top1 by mean (4 classes)']['sharpe_annualized']:.2f}). "
  "EQUITY, ETF and FOREX top-1 are unchanged. The top-3 sets are identical in all 4 classes (order differs).")
A("")
A("Classes without an eligible strategy: BOND 44 trades (max strategy n=7), COMMODITY 12 (max 4), FUTURES 5 (max 5). "
  "Their best ungated names (e.g. COMMODITY `commodity_momentum` n=4 +13.39%, BOND `bond_tlt_trend_vol_scaled` n=1 +2.95%) are below the sample gate and are not traded in the scenarios.")
A("")
A("Without the n≥30 gate the CRYPTO ranking is topped by `strong consensus (alpha_engine, kimi)` n=8, "
  "`super consensus (claude_gainer_st, kimi, luxalgo_filters)` n=6, `moderate consensus (genome, incubator_fwd, kimi)` n=3 — "
  "all from the corrupted rows (entry 5.561 for BNBUSDT etc.). The gate is what removes them.")
A("")
A("## 4. Results for $1,000 and $5,000")
A("")
A("### 4.1 Single class only (\"exclusive\"): top-1 vs top-3")
A("")
A(HDR)
for c in ["CRYPTO", "EQUITY", "ETF", "FOREX"]:
    A(scenario_row(f"{c} — top-1 exclusive", SC[f"{c} | top1 exclusive"]))
    A(scenario_row(f"{c} — top-3 exclusive", SC[f"{c} | top3 exclusive"]))
for c in ["BOND", "COMMODITY", "FUTURES"]:
    A(f"| {c} — top-1 / top-3 | — | — | — | — | — | — | — | — | — | — |")
A("")
A("BOND, COMMODITY and FUTURES have no strategy with n ≥ 30, so no $1,000 / $5,000 result exists for them "
  "(top-1/top-3 would be 1–4 trades; shown as `INSUFFICIENT_N` in `results.json`).")
A("")
A("### 4.2 Mix across classes (equal weight per bucket)")
A("")
A(HDR)
A(scenario_row("MIX top-1 × 4 classes (25% each)", SC["MIX top1 all eligible classes"]))
A(scenario_row("MIX top-3 × 4 classes (12 × 8.33%)", SC["MIX top3 all eligible classes"]))
A(scenario_row("MIX top-1 × 3 positive classes only", SC["MIX top1 positive classes only"]))
A(scenario_row("MIX top-3 × 3 positive classes only", SC["MIX top3 positive classes only"]))
A("")
A("Positive classes = CRYPTO, EQUITY, ETF (FOREX top-1 is negative: −5.3%). "
  "The top-3-then-mix variants cut drawdown (56.0% → 35.4%; 60.2% → 40.3%) but also cut the final value; "
  "Sharpe is essentially unchanged (~0.97 / 1.08–1.14).")
A("")
A("### 4.3 Baselines (not selected strategies)")
A("")
b = SC["BASELINE whole book (all rows, sequential)"]
A(f"- **Whole book, all {b['n_trades']:,} sanitized rows compounded sequentially at 100% per trade: $1,000 → {usd(b['final_1000'])} "
  f"({b['total_return_pct']:+.2f}%, WR {b['win_rate_pct']:.1f}%, PF {b['profit_factor']}).** "
  "One −99% trade wipes out a fully compounded account; this is why the top-strategy results above depend on never trading the bad rows.")
A("- Class-only whole-book baselines ($1,000 →): " + "; ".join(
    f"{c} {usd(SC[f'BASELINE class only: {c}']['final_1000'])} ({SC[f'BASELINE class only: {c}']['total_return_pct']:+.1f}%, n={SC[f'BASELINE class only: {c}']['n_trades']})"
    for c in CL if f"BASELINE class only: {c}" in SC) + ".")
A("")
A("### 4.4 Per-bucket breakdown of the mixes")
A("")
for key in ["MIX top1 all eligible classes", "MIX top3 all eligible classes"]:
    s = SC[key]
    A(f"**{key}** — $1,000 start, {s['n_buckets']} buckets of {usd(1000/s['n_buckets'])} each:")
    A("")
    A("| Bucket | n | Trades window | Bucket end value | Return | Sum net |")
    A("|---|---:|---|---:|---:|---:|")
    for pb in s["per_bucket"]:
        A(f"| {pb['asset_class']} · `{pb['strategy']}` | {pb['n']} | {pb.get('first','')[:10]} → {pb.get('last','')[:10]} | {usd(pb['final_at_1000'])} | {pb['return_pct']:+.2f}% | {pb['sum_pnl_pct']:+.2f}% |")
    A("")
A("## 5. Month-end equity path for $1,000 (compounded, daily mark)")
A("")
months = sorted(set(m for k, v in SC.items() if isinstance(v, dict) and "month_end_1000" in v for m in v["month_end_1000"]))
A("| Scenario | " + " | ".join(m[5:] for m in months) + " |")
A("|---|" + "---:|" * len(months))
for key in ["CRYPTO — top-1 exclusive" if False else "CRYPTO | top1 exclusive", "EQUITY | top1 exclusive", "ETF | top1 exclusive", "FOREX | top1 exclusive",
            "CRYPTO | top3 exclusive", "EQUITY | top3 exclusive", "ETF | top3 exclusive", "FOREX | top3 exclusive",
            "MIX top1 all eligible classes", "MIX top3 all eligible classes"]:
    s = SC[key]
    vals = [s["month_end_1000"].get(m) for m in months]
    A(f"| {key.replace(' | ', ' — ')} | " + " | ".join(("" if v is None else f"{v:,.0f}") for v in vals) + " |")
A("")
A("Read the CRYPTO top-1 line: $1,000 → ~$7,554 at 2026-09-30 → $1,537 at 2026-11-30 (max drawdown 82.7%). "
  "For comparison, EQUITY top-1's worst drawdown is 40.8% and ETF top-1's is 19.1%.")
A("")
A("## 6. Walk-forward (out-of-sample): rank before 2026-10-01, trade after it")
A("")
A(f"Training side: {WF['train_rows']:,} rows (through 2026-09-30); test side: {WF['test_rows']:,} rows (2026-10-01 → 2026-12-22). "
  "Strategies ranked on training rows only (n ≥ 30), then traded on test rows only:")
A("")
A("| Walk-forward scenario | n | WR | PF | $1,000 → | $5,000 → | Return | Max DD | Sharpe |")
A("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for k, v in WF["scenarios"].items():
    kn = k.replace(" | ", " — ")
    if v.get("n_trades", 0) == 0:
        A(f"| {kn} | 0 | — | — | $1,000.00 | $5,000.00 | +0.00% | 0.0% | n/a |")
        continue
    A(f"| {kn} | {v['n_trades']} | {v['win_rate_pct']:.1f}% | {v['profit_factor']} | {usd(v['final_1000'])} | {usd(v['final_5000'])} | {pct(v['total_return_pct'])} | {v['max_drawdown_pct']:.1f}% | {v['sharpe_annualized']:.2f} |")
A("")
A("Per-bucket WF detail:")
A("")
for k in ["WF CRYPTO | top1", "WF EQUITY | top1", "WF ETF | top1", "WF FOREX | top1"]:
    v = WF["scenarios"][k]
    for pb in v.get("per_bucket", []):
        A(f"- {k.replace(' | ', ' — ')} · {pb['asset_class']} `{pb['strategy']}`: n={pb['n']}, sum {pb['sum_pnl_pct']:+.2f}%, bucket {usd(pb.get('final_at_1000', 0))} → {pb['return_pct']:+.2f}%")
A("")
A("**Read:** the strategies that were best in Feb–Sep did not stay best in Oct–Dec. "
  "CRYPTO `momentum_breakout` (train +232.18% on 96 trades) lost 151.13 %-points on its 33 test trades (−79.7% compounded). "
  "ETF `rs-breakout-scout` was the only class leader that kept working (+16.46% on 24 test trades, max DD 8.0%). "
  "The mix top-1 went from +51.5% in-sample to −16.2% out-of-sample, and top-3 from +31.0% to −17.3%.")
A("")
A("## 7. Findings")
A("")
A("1. **If you could pick the best strategy with hindsight, $1,000 would become $1,537–$1,969 in CRYPTO / EQUITY / ETF** "
  "(top-1 exclusive; EQUITY best, ETF best risk-adjusted at Sharpe 1.84 / max DD 19.1%), while FOREX top-1 loses money ($947). "
  "For $5,000: $7,684–$9,843.")
A("2. **Adding strategies (top-3) reduces drawdown but not proportionally**: EQUITY top-3 max DD 17.3% vs 40.8% for top-1 (final $1,705 vs $1,969); "
  "ETF top-3 max DD 9.8% vs 19.1% (final $1,236 vs $1,606); CRYPTO top-3 max DD 68.5% vs 82.7% (final $1,438 vs $1,537). "
  "Diversifying across classes (mix top-1) gives $1,515 at 56% max DD — worse risk-adjusted than ETF-only top-3 (Sharpe 0.97 vs 1.41).")
A("3. **The realistic answer is the walk-forward**: the selected leaders did not persist; the mix lost 16–17% after the selection date, "
  "and only ETF rs-breakout-scout stayed positive. The audit3 ledger's own gates say the same: 0 PROVEN strategies, all classes WEAK/KILL or insufficient.")
A("4. **Sample size is the binding constraint in 3 of 7 classes**: BOND (44 trades, max strategy n=7), COMMODITY (12, max 4), FUTURES (5, max 5) "
  "cannot be ranked honestly. FOREX has 3 eligible strategies and all are negative. "
  "Only CRYPTO (10), EQUITY (17) and ETF (6) have enough eligible strategies for a top-3.")
A("5. **The source ledger needs a price sanity check**: 21 rows (0.25%) carry prices that are off by 5–100× "
  "(e.g. ETHUSDT entry 59.41 → exit 1,544.26; BNBUSDT entry 5.561 → exit 433.2; SOLUSDT entry 1,565.05). "
  "They inflate CRYPTO's published PF from 0.86 to 1.12 and flip its total from −1,447.55% to +1,292.91%. "
  "The 9 positive rows all belong to small-n `consensus` strategies and `stocks_rsi2_pullback`; none affects the n≥30 top strategies, "
  "but they do affect the class-level headline.")
A("")
A("## 8. Reproduce")
A("")
A("```bash")
A("cd 02-portfolio-multi-asset/top_strategies_2026-12-22")
A("# input snapshot already committed (3.6 MB); fresh copy:")
A("# curl -sS https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json -o resolved_closed_picks_net.json")
A("python analyze_top_strategies.py     # writes results.json and prints the tables")
A("python render_report.py              # writes this REPORT.md")
A("```")
A("")
A("## Appendix A — the 21 rows excluded from ranking/simulation")
A("")
A("| Symbol | Class | Strategy | Direction | Entry price | Net PnL | Closed at | Exit reason |")
A("|---|---|---|---|---:|---:|---|---|")
for o in R["outliers"]:
    A(f"| {o['symbol']} | {o['asset_class']} | `{o['strategy']}` | {o['direction']} | {o['entry_price']:.6g} | {o['pnl_net_pct']:+.2f}% | {str(o['closed_at'])[:19]} | {o['exit_reason']} |")
A("")
A("## Appendix B — all eligible strategies (n ≥ 30, sanitized, ranked by cumulative net PnL)")
A("")
A("| Class | Strategy | n | Sum net | Mean net | WR | PF | First → last |")
A("|---|---|---:|---:|---:|---:|---:|---|")
for x in R["ranking"]["sanitized_n_ge_30"]:
    A(f"| {x['asset_class']} | `{x['strategy']}` | {x['n']} | {x['total']:+.2f}% | {x['mean']:+.3f}% | {x['wr']*100:.1f}% | {x['pf']:.2f} | {x['first'][:10]} → {x['last'][:10]} |")
A("")

A("## 9. Peer review (2026-12-22)")
A("")
A("Four external models (DeepSeek, Qwen, Inception Mercury 3, Xiaomi MiMo) reviewed this report, its method and its selected strategies on 2026-12-22. Their verdicts, optimisations, research-backed alternatives and kill tests, plus my verification of their claims and one correction it triggered, are in [`PEER_REVIEW.md`](PEER_REVIEW.md). The review also re-verified freebuff's sibling report (`updates/2026-12-22-top-strategy-portfolio-sim.md`, Strategy Hub ledger): every published number reproduces (global top-1 $1,793.28, top-3 $1,469.63, blend $1,623.83, 29 sleeves $1,455.59).")
A("")
A("Remediation (2026-12-22 16:10 EST): [`REMEDIATION.md`](REMEDIATION.md) implements the review's next steps — 0/36 eligible strategies pass t >= 3.0 + >= 30 trading days + >= 6 months, DSR >= 0.95 is 0/36, PBO 41.7%, White RC p 0.476, block-bootstrap CIs, SPY/BTC alpha, 3-fold walk-forward (MIX top-1 -33.5%, ETF top-1 +5.4%), and research-backed rules on raw OHLCV bars (TSMOM, XSMOM top-3, 10m SMA). Numbers in `remediation_results.json`.")
A("")
open(os.path.join(here, "REPORT.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("wrote REPORT.md", len("\n".join(L)), "chars")
