#!/usr/bin/env python3
"""Render REMEDIATION.md from remediation_results.json.

Run after remediate_top_strategies.py:
    python render_remediation.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "remediation_results.json")
OUT = os.path.join(HERE, "REMEDIATION.md")


def fmt(v, nd=2):
    if v is None:
        return "n/a"
    if isinstance(v, bool):
        return "YES" if v else "NO"
    if isinstance(v, (int,)) and not isinstance(v, bool):
        return f"{v:,}"
    if isinstance(v, float):
        return f"{v:,.{nd}f}"
    return str(v)


def main():
    R = json.load(open(RES, encoding="utf-8"))
    L = []
    A = L.append
    meta = R["meta"]
    di = R["data_integrity"]
    gates = R["selection_gates"]
    boot = R["bootstrap_cis"]
    cs = R["cost_stress_final_1000"]
    bm = R["benchmarks"]
    al = R["benchmark_alpha_daily_ols"]
    rec = R["recommended_mixes"]
    mf = R["multi_fold_walk_forward"]
    mfs = R["multi_fold_summary"]
    rb = R["research_backed_rules"]

    A("# Remediation after the 4-model peer review of the top-strategy analysis")
    A("")
    A("**Date:** 2026-12-22 16:10 EST")
    A("**Author:** hermes-deepseek-flash (Hermes local worker, desktop-081g9oh)")
    A("**Follows:** [`PEER_REVIEW.md`](PEER_REVIEW.md) (sections 3.1 and 6 list the flaws and next steps implemented here)")
    A(f"**Inputs:** `resolved_closed_picks_net.json` ({meta['ledger_rows']:,} rows, {meta['sanitized_rows']:,} sanitized; generated_at {meta['ledger_generated_at']}; rows_sha256 `{meta['rows_sha256']}`), `results.json`, `benchmarks_daily.csv.gz` (daily OHLC via yfinance, auto_adjust=True; 12 ETFs + BTC/ETH; frozen 2026-12-22 16:05 EST)")
    A("**Reproduce:** `python remediate_top_strategies.py` -> `remediation_results.json`; `python render_remediation.py` -> this file. `python fetch_benchmarks.py` re-downloads the OHLC CSV.")
    A("**Seed:** %d; bootstrap B=%d, mean block %d days; White RC B=%d." % (meta["seed"], meta["bootstrap_B"], meta["bootstrap_mean_block_days"], R["white_reality_check"]["B"]))
    A("")
    A("## 0. Bottom line")
    A("")
    A("- **FOREX: KILL.** Top-1 `london-breakout-scout` n=64, sum -5.36%, mean -0.084%, PF 0.67, 0 trades in every walk-forward fold. Its class top-1 is the least-bad loser.")
    A(f"- **Statistical gates: 0 of {gates['n_eligible']} eligible strategies pass.** Requiring naive t >= 3.0 (Harvey-Liu-Zhu), >= 30 distinct trading days and >= 6 months: {gates['n_naive_t_ge_3']} has t >= 3.0 (`prediction_market_consensus`, 79 trades in 9 days), {gates['n_distinct_days_ge_30']} have >= 30 trading days, {gates['n_months_ge_6']} have >= 6 months, **{gates['n_pass_conjunctive_t3_days30_months6']} pass all three**.")
    A(f"- **Deflated Sharpe Ratio >= 0.95: {R['dsr']['n_dsr_ge_095_N36']} of {gates['n_eligible']} at N={R['dsr']['N_trials_eligible']} and {R['dsr']['n_dsr_ge_095_N296']} of {gates['n_eligible']} at N={R['dsr']['N_trials_estate_hub']}** (all trials). **PBO (CSCV S=16) = {R['pbo_cscv']['pbo']:.1%}** (gate is <= 10%). **White Reality Check p = {R['white_reality_check']['p_value']:.3f}** (best bucket `{R['white_reality_check']['best_strategy']}`; gate p < 0.05).")
    A(f"- **Block bootstrap (10,000 resamples, block 10 days)** of the headline mixes: MIX top-1 $1,000 -> ${fmt(boot['MIX top1 (4 classes)']['point']['final_1000'])} (95% CI ${fmt(boot['MIX top1 (4 classes)']['final_1000_ci95'][0])} to ${fmt(boot['MIX top1 (4 classes)']['final_1000_ci95'][1])}, P(final > $1,000) = {boot['MIX top1 (4 classes)']['p_final_gt_1000']:.1%}, P(max DD worse than -25%) = {boot['MIX top1 (4 classes)']['p_maxdd_worse_than_25pct']:.1%}); MIX top-3 ${fmt(boot['MIX top3 (4 classes)']['point']['final_1000'])} (CI ${fmt(boot['MIX top3 (4 classes)']['final_1000_ci95'][0])} to ${fmt(boot['MIX top3 (4 classes)']['final_1000_ci95'][1])}); ETF top-1 ${fmt(boot['ETF top1']['point']['final_1000'])} (CI ${fmt(boot['ETF top1']['final_1000_ci95'][0])} to ${fmt(boot['ETF top1']['final_1000_ci95'][1])}, P(loss) = {1-boot['ETF top1']['p_final_gt_1000']:.1%}).")
    A(f"- **No alpha vs SPY**: daily-OLS alpha t is below 1.65 for every line-up (ETF top-1 t={al['ETF top1']['vs_SPY']['t_alpha']}, EQUITY+ETF t={al['EQUITY+ETF top1']['vs_SPY']['t_alpha']}, EQUITY top-1 t={al['EQUITY top1']['vs_SPY']['t_alpha']}, MIX top-1 t={al['MIX top1 (4 classes)']['vs_SPY']['t_alpha']}; CRYPTO top-1 vs BTC t={al['CRYPTO top1']['vs_BTC']['t_alpha']}). Over the ledger period SPY +{bm['ledger_period']['SPY_total_pct']}%, QQQ +{bm['ledger_period']['QQQ_total_pct']}%, BTC-USD {bm['ledger_period']['BTC-USD_total_pct']}%.")
    A(f"- **Cost stress**: ETF top-1 ${fmt(cs['1x']['ETF top1'])} (1x) -> ${fmt(cs['2x']['ETF top1'])} (2x) -> ${fmt(cs['3x']['ETF top1'])} (3x); MIX top-1 ${fmt(cs['1x']['MIX top1 (4 classes)'])} -> ${fmt(cs['2x']['MIX top1 (4 classes)'])} -> ${fmt(cs['3x']['MIX top1 (4 classes)'])}.")
    A(f"- **Multi-fold walk-forward (3 folds, 2 months each, re-selected on each train side)**: MIX top-1 {mfs['MIX top1']['compounded_return_pct']:+.2f}% compounded (positive folds {mfs['MIX top1']['positive_folds']}/3), MIX top-3 {mfs['MIX top3']['compounded_return_pct']:+.2f}%, EQUITY top-1 {mfs['EQUITY top1']['compounded_return_pct']:+.2f}%, CRYPTO top-1 {mfs['CRYPTO top1']['compounded_return_pct']:+.2f}%, **ETF top-1 {mfs['ETF top1']['compounded_return_pct']:+.2f}%** (fold finals {mfs['ETF top1']['fold_finals_1000']}).")
    A("- **Only ETF `rs-breakout-scout` is a candidate**: in-sample +60.55% ($1,605.55, 86 trades), single-split walk-forward +16.46% (n=24), multi-fold +5.44% (2/3 folds positive), max drawdown 19.1%, alpha t 1.53, 0 statistical gates passed. **CANDIDATE ONLY — not proven, paper forward only.**")
    A("- **Research-backed rules on raw OHLCV bars** (12 ETFs, monthly rebalance at month-end close, next open fills, 5 bps/side): full 2010-2026 TSMOM EW CAGR 8.78% / Sharpe 0.737 / maxDD -22.3% vs SPY 13.57% / 0.830 / -33.7%; OOS 2024-2026 TSMOM 13.88% / 1.158 / -12.1% vs SPY 17.03% / 1.053 / -18.8%; XSMOM top-3 OOS 21.69% / 1.308 / -12.9%; EW-12ETF OOS 14.54% / 1.271 / -11.9%. On the ledger window (2026-02-17 to 2026-12-22): TSMOM +4.57%, XSMOM top-3 +21.06%, EW +5.14%, SPY +7.77%, QQQ +11.62%.")
    A("- **Recommendation:** stop parameter search in the current ledger (0 of 36 pass any statistical gate; more variants lower DSR further). Fix data ingestion first (entry timestamps, price sanity), run the research-backed rules forward with pre-registered specs, and keep ETF `rs-breakout-scout` in forward paper only.")
    A("")
    A("## 1. Data integrity (section 1 of the peer-review next steps)")
    A("")
    A("| Check | Value |")
    A("|---|---|")
    for k, v in di["consistency"].items():
        A(f"| `{k}` | {v} |")
    A(f"| ledger rows / sanitized | {di['ledger_counts'].get('kept_rows')} kept of {di['ledger_counts'].get('input_rows')} input; excluded_by_reason {json.dumps(di['ledger_counts'].get('excluded_by_reason'))} |")
    A("")
    A("**Outlier rule (outcome-based, flagged by the peer review):** " + di["outlier_rule"]["rule"] + f" -> {di['outlier_rule']['dropped_rows']} rows: {di['outlier_rule']['positive_rows']} positive rows ({di['outlier_rule']['positive_sum_pct']:+,.2f} pts) and {di['outlier_rule']['negative_rows']} negative rows ({di['outlier_rule']['negative_sum_pct']:+,.2f} pts). The review's critique is accepted: the correct place to reject them is ingestion.")
    A("")
    A("**Recommended ingestion guard (instead of the outcome bucket rule):** " + di["ingestion_guard_recommended"])
    A("")
    A("**Suspicious strategy profiles (data-integrity flags, not used by any n>=30 selection):**")
    A("")
    A("| Strategy | n | in sanitized | class(es) | WR | mean net % | sum net % | distinct closed_at days | first | last |")
    A("|---|---:|---:|---|---:|---:|---:|---:|---|---|")
    for s in di["suspicious_strategies"]:
        A(f"| `{s['strategy']}` | {s['n']} | {s['in_sanitized']} | {', '.join(f'{k} {v}' for k, v in s['classes'].items())} | {s['win_rate_pct']}% | {s['mean_net_pct']} | {s['sum_net_pct']} | {s['distinct_days']} | {s['first'][:10]} | {s['last'][:10]} |")
    A("")
    A("## 2. Selection-aware statistics (section 3 of the next steps)")
    A("")
    A(f"Eligible set: {gates['n_eligible']} strategies with n >= 30 closed trades on the sanitized ledger (CRYPTO 10, EQUITY 17, ETF 6, FOREX 3). Naive t = mean/(std/sqrt(n)) per trade. Clustered t = close-date (EST) clustered standard error. Distinct days = distinct `closed_at` dates; closes/active day = n / distinct days; closes/span day = n / calendar span days (this is the `closes_per_day` in `peer_review/verification.json`). Months = distinct calendar months.")
    A("")
    A("| Gates | Count |")
    A("|---|---:|")
    A(f"| eligible (n >= 30) | {gates['n_eligible']} |")
    A(f"| naive t >= 3.0 | {gates['n_naive_t_ge_3']} |")
    A(f"| clustered t >= 3.0 | {gates['n_clustered_t_ge_3']} |")
    A(f"| distinct days >= 30 | {gates['n_distinct_days_ge_30']} |")
    A(f"| months >= 6 | {gates['n_months_ge_6']} |")
    A(f"| pass all three (t >= 3.0, days >= 30, months >= 6) | {gates['n_pass_conjunctive_t3_days30_months6']} |")
    A("")
    A("| Class | Strategy | n | Sum % | Mean % | WR % | Naive t | Clustered t | Days | Span | Close/active day | Close/span day | Months | Best share of sum | DSR N=36 | DSR N=296 |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in sorted(R["selection_stats"], key=lambda x: (["CRYPTO", "EQUITY", "ETF", "FOREX"].index(x["asset_class"]), -x["sum_pct"])):
        k = f"{r['asset_class']}::{r['strategy']}"
        d = R["dsr"]["per_bucket"][k]
        A(f"| {r['asset_class']} | `{r['strategy']}` | {r['n']} | {r['sum_pct']:+.2f} | {r['mean_pct']:+.4f} | {r['wr_pct']:.1f} | {fmt(r['naive_t'],3)} | {fmt(r['clustered_t'],3)} | {r['distinct_days']} | {r['span_days']} | {r['closes_per_active_day']:.2f} | {r['closes_per_span_day']:.2f} | {r['months']} | {fmt(r['best_trade_share_of_sum_pct'],1)} | {d['dsr_N36']:.3f} | {d['dsr_N296']:.3f} |")
    A("")
    A("**DSR method:** " + R["dsr"]["method"] + f". SR0 at N={R['dsr']['N_trials_eligible']} = {next(iter(R['dsr']['per_bucket'].values()))['sr0_N36']} (daily SR units); SR0 at N={R['dsr']['N_trials_estate_hub']} = {next(iter(R['dsr']['per_bucket'].values()))['sr0_N296']}. Max DSR at N=36: {max(v['dsr_N36'] for v in R['dsr']['per_bucket'].values()):.3f} ({max(R['dsr']['per_bucket'], key=lambda k: R['dsr']['per_bucket'][k]['dsr_N36'])}); at N=296: {max(v['dsr_N296'] for v in R['dsr']['per_bucket'].values()):.3f}.")
    A("")
    A(f"**PBO (CSCV):** S={R['pbo_cscv']['S']}, {R['pbo_cscv']['n_splits']:,} splits, {R['pbo_cscv']['n_strategies']} strategies, T={R['pbo_cscv']['T_days']} days -> **PBO = {R['pbo_cscv']['pbo']:.4f}** (gate PBO <= 0.10: {fmt(R['pbo_cscv']['gate_pbo_le_0_10'])}). " + R["pbo_cscv"]["note"] + ".")
    A("")
    A(f"**White Reality Check:** B={R['white_reality_check']['B']}, mean block {R['white_reality_check']['mean_block_days']} days, best bucket `{R['white_reality_check']['best_strategy']}` (mean daily {R['white_reality_check']['best_mean_daily_pct']:.4f}%), V={R['white_reality_check']['V']}, **p = {R['white_reality_check']['p_value']}** -> fail to reject the null that no strategy has positive mean. Gate p < 0.05.")
    A("")
    A("## 3. Stationary block-bootstrap CIs (10,000 resamples, block 10 days)")
    A("")
    A("Resampling the daily portfolio return series of each line-up (same daily marked equity as `results.json`); for each bootstrap path: final $1,000, CAGR, max drawdown, Sharpe x sqrt(365).")
    A("")
    A("| Line-up | Point final | 95% CI final | CAGR % 95% CI | Max DD % 95% CI | Sharpe 95% CI | P(final > $1,000) | P(max DD worse than -25%) |")
    A("|---|---:|---|---|---|---|---:|---:|")
    for name, v in boot.items():
        pt = v["point"]
        A(f"| {name} | ${fmt(pt.get('final_1000'))} | [${fmt(v['final_1000_ci95'][0])}, ${fmt(v['final_1000_ci95'][1])}] | [{fmt(v['cagr_pct_ci95'][0])}, {fmt(v['cagr_pct_ci95'][1])}] | [{fmt(v['max_drawdown_pct_ci95'][0])}, {fmt(v['max_drawdown_pct_ci95'][1])}] | [{fmt(v['sharpe_ci95'][0],3)}, {fmt(v['sharpe_ci95'][1],3)}] | {v['p_final_gt_1000']:.1%} | {v['p_maxdd_worse_than_25pct']:.1%} |")
    A("")
    A("Reading: the in-sample MIX top-1 has a 30.9% bootstrap probability of ending below $1,000 and a 96.8% probability of a drawdown deeper than 25%. The ETF top-1 is the only line-up with P(loss) < 10% and P(max DD < -25%) = 13.0%, but its CI is still wide ($866 to $3,331) and it has no statistical gate pass.")
    A("")
    A("## 4. Cost stress (ledger cost model x1 / x2 / x3)")
    A("")
    A("Net at x2 = pnl_net - (pnl_gross - pnl_net); net at x3 = pnl_net - 2*(pnl_gross - pnl_net).")
    A("")
    A("| Line-up | 1x | 2x | 3x |")
    A("|---|---:|---:|---:|")
    for name in cs["1x"]:
        A(f"| {name} | ${fmt(cs['1x'][name])} | ${fmt(cs['2x'][name])} | ${fmt(cs['3x'][name])} |")
    A("")
    A("## 5. Benchmarks and alpha (section 4/5 of the next steps)")
    A("")
    A("Frozen OHLC snapshot (`benchmarks_daily.csv.gz`, fetched 2026-12-22 16:05 EST; the 2026-12-22 bar was still trading — an earlier 15:50 EST pull gave SPY +59.38% / BTC +2.93% for the 2024-2026 window).")
    A("")
    A("| Window | Start | End | SPY | QQQ | BTC-USD | TLT |")
    A("|---|---|---|---:|---:|---:|---:|")
    for lab, v in bm.items():
        A(f"| {lab} | {v['start']} | {v['end']} | {v['SPY_total_pct']:+.2f}% | {v['QQQ_total_pct']:+.2f}% | {v['BTC-USD_total_pct']:+.2f}% | {v['TLT_total_pct']:+.2f}% |")
    A("")
    A("Daily OLS of each line-up's daily return on SPY daily return over the ledger period (309 calendar days, 2026-02-17 to 2026-12-22; CRYPTO also vs BTC-USD):")
    A("")
    A("| Line-up | Benchmark | Alpha (ann.) | t(alpha) | Beta | R2 | Days |")
    A("|---|---|---:|---:|---:|---:|---:|")
    for name, v in al.items():
        for bname, r in v.items():
            A(f"| {name} | {bname.replace('vs_','')} | {r['alpha_ann_pct']:+.2f}% | {r['t_alpha']:+.3f} | {r['beta']:+.3f} | {r['r2']:.3f} | {r['n_days']} |")
    A("")
    A("No line-up has alpha t > 2 (max is ETF top-1 at 1.533). The ledger period was positive for SPY (+7.77%) and QQQ (+11.62%) and sharply negative for BTC (-31.32%); the MIX top-1 is not distinguishable from noise.")
    A("")
    A("## 6. Recommended line-ups after killing FOREX and top-1-negative classes (section 1 of the next steps)")
    A("")
    A("| Line-up | Buckets | In-sample final | Bootstrap 95% CI | Cost 2x / 3x | Single-split WF (>= 2026-10-01) | Multi-fold compounded | Verdict |")
    A("|---|---|---:|---|---|---|---:|---|")
    for name in ["ETF top1", "ETF top3", "EQUITY top1", "EQUITY+ETF top1", "MIX top1 (4 classes)", "MIX top3 (4 classes)"]:
        v = rec[name]
        ins = v["in_sample"]["final_1000"]
        ci = v["bootstrap"]["final_1000_ci95"]
        wf = v["walk_forward"]
        wfs = f"${fmt(wf['final_1000'])} ({wf['total_return_pct']:+.2f}%, n={wf['n_trades']})" if wf else "n/a"
        mfkey = {"ETF top1": "ETF top1", "ETF top3": "ETF top3", "EQUITY top1": "EQUITY top1", "MIX top1 (4 classes)": "MIX top1", "MIX top3 (4 classes)": "MIX top3"}.get(name)
        mfs_txt = f"{mfs[mfkey]['compounded_return_pct']:+.2f}% ({mfs[mfkey]['positive_folds']}/3 folds positive)" if mfkey and mfkey in mfs else "n/a"
        if name == "ETF top1":
            verdict = "CANDIDATE ONLY — not proven"
        elif name in ("EQUITY top1", "EQUITY+ETF top1"):
            verdict = "NOT_PROVEN — in-sample only, WF negative (EQUITY) / no WF"
        elif name == "ETF top3":
            verdict = "NOT_PROVEN — WF +3.25% but multi-fold negative"
        else:
            verdict = "REJECT — WF negative (single-split and multi-fold)"
        A(f"| {name} | {', '.join(v['buckets'])} | ${fmt(ins)} | [${fmt(ci[0])}, ${fmt(ci[1])}] | ${fmt(v['cost_stress_final_1000']['2x'])} / ${fmt(v['cost_stress_final_1000']['3x'])} | {wfs} | {mfs_txt} | {verdict} |")
    A("")
    A("## 7. Multi-fold walk-forward (section 3 of the next steps)")
    A("")
    A("Three folds of two months; in each fold the ranking is re-computed on trades strictly before the fold start (sanitized, n >= 30, ranked by cumulative net PnL) and the selected buckets are simulated on the fold's test trades only.")
    A("")
    A("| Fold | Train window | Test window | Train rows | Test rows | Eligible classes | MIX top1 | MIX top3 | ETF top1 | EQUITY top1 | CRYPTO top1 |")
    A("|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|")
    for label in ["fold1", "fold2", "fold3"]:
        v = mf[label]
        if v.get("status") == "EMPTY":
            A(f"| {label} | | {v['split']}..{v['end']} | 0 | 0 | n/a | | | | | |")
            continue
        sc = v["scenarios"]
        def g(k):
            x = sc.get(k)
            return f"${fmt(x['final_1000'])} ({x['total_return_pct']:+.2f}%, n={x['n_trades']})" if x else "n/a"
        A(f"| {label} | < {v['split']} | {v['split']} to {v['end']} | {v['train_rows']:,} | {v['test_rows']:,} | {', '.join(v['eligible_classes'])} | {g('MIX top1')} | {g('MIX top3')} | {g('ETF top1')} | {g('EQUITY top1')} | {g('CRYPTO top1')} |")
    A("")
    A("| Scenario | Fold finals | Compounded final | Compounded return | Positive folds |")
    A("|---|---|---:|---:|---:|")
    for k, v in mfs.items():
        A(f"| {k} | {v['fold_finals_1000']} | ${fmt(v['compounded_final_1000'])} | {v['compounded_return_pct']:+.2f}% | {v['positive_folds']}/3 |")
    A("")
    A("Selections per fold:")
    for label in ["fold1", "fold2", "fold3"]:
        v = mf[label]
        if v.get("status") == "EMPTY":
            continue
        A(f"- **{label}** (train < {v['split']}): top1 {json.dumps(v['selections_top1'])}; top3 {json.dumps(v['selections_top3'])}")
    A("")
    A("Reading: the top-1 and top-3 mixes lose money out of sample in 2 of 3 folds (compounded -33.5% / -25.4%). ETF top-1 is positive in 2 of 3 folds (+5.44% compounded) but its fold finals ([$888, $1,155, $1,028]) are small and well within noise. CRYPTO top-1 loses 99% in fold 1.")
    A("")
    A("## 8. Research-backed rules on raw OHLCV bars (section 4 of the next steps)")
    A("")
    A(f"Universe: {', '.join(rb['universe'])} (12 ETFs all listed before 2010). Monthly rebalance: signal at month-end close, execution at next trading day's open, 5 bps per side on turnover (10 bps sensitivity shown), no leverage, cash earns 0%. Rules: `tsmom_ew` = equal weight in assets with positive 12-month return; `tsmom_vol` = same but weight proportional to 1/(20-day realised vol); `sma10m` = equal weight in assets above their 200-day SMA; `xsmom_top3` = top-3 by 12-1 month return if positive. Sharpe uses daily returns x sqrt(252).")
    A("")
    A("| Rule | Period | Total % | CAGR % | Max DD % | Sharpe | Days |")
    A("|---|---|---:|---:|---:|---:|---:|")
    for rule, periods in rb["rules"].items():
        if rule.endswith("10bps_full"):
            continue
        for lab in ["full_2010_2026", "is_2010_2023", "oos_2024_2026", "ledger_window"]:
            v = periods.get(lab)
            if v:
                A(f"| `{rule}` | {lab} | {v['total_pct']:+.2f} | {v['cagr_pct']:+.2f} | {v['max_drawdown_pct']:.2f} | {v['sharpe_daily_x_sqrt252']:.3f} | {v['days']} |")
    v = rb["rules"]["tsmom_ew_10bps_full"]
    A(f"| `tsmom_ew` (10 bps/side) | full_2010_2026 | {v['total_pct']:+.2f} | {v['cagr_pct']:+.2f} | {v['max_drawdown_pct']:.2f} | {v['sharpe_daily_x_sqrt252']:.3f} | {v['days']} |")
    for sym, periods in rb["benchmarks"].items():
        for lab in ["full_2010_2026", "is_2010_2023", "oos_2024_2026", "ledger_window"]:
            v = periods.get(lab)
            if v:
                A(f"| benchmark `{sym}` | {lab} | {v['total_pct']:+.2f} | {v['cagr_pct']:+.2f} | {v['max_drawdown_pct']:.2f} | {v['sharpe_daily_x_sqrt252']:.3f} | {v['days']} |")
    A("")
    A("Notes: " + rb["notes"])
    A("")
    A("Reading: over the full 2010-2026 period none of these four textbook rules beats SPY or QQQ on CAGR or Sharpe; their value is drawdown reduction (TSMOM max DD -22.3% vs SPY -33.7%). In the 2024-2026 OOS window XSMOM top-3 (+79.2%, Sharpe 1.308, maxDD -12.9%) beats SPY (+59.6%, 1.053, -18.8%) and QQQ (+68.6%, 0.904, -22.8%), while TSMOM EW trails SPY on return but has a lower drawdown. Over the ledger window (2026-02-17 to 2026-12-22) XSMOM top-3 returned +21.06% vs SPY +7.77%, QQQ +11.62% and equal-weight 12 ETFs +5.14%. The in-sample top-1 ledger baskets were higher in the same window (MIX top-1 +51.46%, ETF top-1 +60.55%, EQUITY top-1 +96.86%) but none of those is out-of-sample: in walk-forward the same line-ups were -16.16% (MIX top-1), +16.46% (ETF top-1, n=24) and -1.43% (EQUITY top-1), and multi-fold -33.5% / +5.4% / -21.4%. These are illustrations of known rules, not a new finding; the OOS window is short (746 trading days) and the 12-ETF universe is a set of 2010 survivors (survivorship bias).")
    A("")
    A("## 9. What did not change, and what the evidence says now")
    A("")
    A("All in-sample figures in `REPORT.md` and `results.json` are unchanged; the independent recomputation here reproduces them:")
    A("")
    A("| Line-up | results.json final | remediation recomputation | Match |")
    A("|---|---:|---:|---|")
    for k, v in R["consistency_vs_results_json"].items():
        A(f"| {k} | ${fmt(v['results_json_final_1000'])} | ${fmt(v['remediation_final_1000'])} | {fmt(v['match'])} |")
    A("")
    A("What the evidence says now, by gate:")
    A("")
    A("| Gate | Result |")
    a1 = rec["ETF top1"]
    A("|---|---|")
    A(f"| Multiple testing (naive t >= 3.0, 36 trials) | FAIL — 0/36 pass; best significant naive t is prediction_market_consensus (3.10) but on 79 trades in 9 days |")
    A("| Deflated Sharpe Ratio >= 0.95 | FAIL — 0/36 (N=36), 0/36 (N=296) |")
    A(f"| PBO <= 0.10 | FAIL — {R['pbo_cscv']['pbo']:.4f} |")
    A(f"| White RC / SPA p < 0.05 | FAIL — p {R['white_reality_check']['p_value']} |")
    A("| Effective sample (>= 30 distinct days, >= 6 months) | FAIL — 0/36 pass together with t >= 3.0 |")
    A("| Bootstrap CI excludes loss | FAIL for MIX top-1/top-3/EQUITY/CRYPTO; PASS (P(loss) 7.4%) for ETF top-1 only |")
    A("| Alpha vs SPY t > 2 | FAIL — max 1.533 (ETF top-1) |")
    A("| Cost stress survives 2x/3x | PASS in dollar terms (ETF top-1 $1,538 / $1,474), but no gate above is cleared |")
    A("| Data-integrity label quirk | `won` is gross-based: 12 rows have won=True but net <= 0 (tiny gross gains eaten by cost); `lost_true_but_net_gt_0` = 0 |")
    A("| Walk-forward positive, >= 30 OOS trades | PARTIAL — ETF top-1 +16.46% on n=24 (< 30); multi-fold +5.44% (2/3 folds); MIX top-1/top-3/EQUITY/CRYPTO negative |")
    A("")
    A("**Verdict:** none of the 12 selected strategies is proven. FOREX is killed. ETF `rs-breakout-scout` is the only candidate for a forward paper slot; the mixes as originally reported (MIX top-1/top-3) fail every statistical and walk-forward gate. The next step is a pre-registered forward test (spec with frozen rule, success criteria and kill rules), not more backtesting.")
    A("")
    A("## 10. Files")
    A("")
    A("| File | What it is |")
    A("|---|---|")
    A("| `remediate_top_strategies.py` | Computes sections 1-8 -> `remediation_results.json` |")
    A("| `render_remediation.py` | Renders this file from `remediation_results.json` |")
    A("| `remediation_results.json` | Every number in this document |")
    A("| `fetch_benchmarks.py` | Downloads OHLC -> `benchmarks_daily.csv.gz` |")
    A("| `benchmarks_daily.csv.gz` | Daily OHLC for SPY, QQQ, TLT, IEF, GLD, DBC, EFA, EEM, XLE, XLV, XLF, XLK, BTC-USD, ETH-USD (yfinance auto_adjust=True) |")
    A("| `peer_review_verify.py`, `peer_review/verification.json` | Per-trade t, days, closes/day, metric sensitivity, sqrt(252) Sharpes, data flags |")
    A("| `REPORT.md`, `results.json` | Original analysis (unchanged numbers) |")
    A("| `PEER_REVIEW.md`, `peer_review/` | The 4-model review, raw answers, prompt, freebuff review |")
    A("")
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes", len(L), "lines")


if __name__ == "__main__":
    main()
