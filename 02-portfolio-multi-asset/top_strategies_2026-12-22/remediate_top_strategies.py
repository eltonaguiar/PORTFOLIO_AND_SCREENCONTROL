#!/usr/bin/env python3
"""Remediation of the top-strategy analysis after the 4-model peer review
(2026-12-22).

Implements the next steps listed in PEER_REVIEW.md section 6:
  1. data integrity flags + the ingestion guard the review asked for
  2. selection-aware statistics on the audit3 ledger: per-trade t (naive and
     clustered by close date), distinct trading days, months, closes/day,
     Deflated Sharpe Ratio, PBO (CSCV S=16), White's Reality Check
  3. stationary block-bootstrap CIs (10,000 resamples, mean block 10 days) for
     the in-sample mixes and the walk-forward ETF bucket
  4. cost stress at 1x / 2x / 3x the ledger cost model
  5. benchmark alpha: each selected bucket and mix regressed on SPY (BTC for
     CRYPTO) daily returns, plus buy-and-hold comparators
  6. recommended line-ups after killing FOREX and any top-1-negative class
  7. multi-fold walk-forward (3 folds) instead of one 3-month split
  8. research-backed rules on raw OHLCV bars (next-open fills, monthly
     rebalance, 12m lookback): TSMOM equal-weight, TSMOM inverse-vol,
     10-month SMA trend, XSMOM top-3, vs SPY/QQQ buy-and-hold

Inputs (all next to this script):
  resolved_closed_picks_net.json   audit3 canonical ledger snapshot (8,457 rows)
  results.json                      output of analyze_top_strategies.py
  benchmarks_daily.csv.gz          daily OHLC for 12 ETFs + BTC/ETH (fetch_benchmarks.py)
Outputs:
  remediation_results.json         every number below
  REMEDIATION.md                   generated tables

Run:
  python remediate_top_strategies.py
"""
import argparse
import json
import math
import os
from itertools import combinations
from statistics import NormalDist

import numpy as np
import pandas as pd

import analyze_top_strategies as base

HERE = os.path.dirname(os.path.abspath(__file__))
ND = NormalDist()
INITIAL = base.INITIAL
EULER = 0.5772156649015329
ETFS = ["SPY", "QQQ", "TLT", "IEF", "GLD", "DBC", "EFA", "EEM", "XLE", "XLV", "XLF", "XLK"]
BOOT_B = 10000
BOOT_BLOCK = 10
RC_B = 2000
SEED = 20261222
# top-1 selections from results.json (rank by total net pnl, sanitized, n>=30)
TOP1 = {"CRYPTO": "momentum_breakout", "EQUITY": "donchian-stock-breakout", "ETF": "rs-breakout-scout", "FOREX": "london-breakout-scout"}
TOP3 = {
    "CRYPTO": ["momentum_breakout", "prediction_market_consensus", "bb-squeeze-breakout-scout"],
    "EQUITY": ["donchian-stock-breakout", "vol-contraction-scout", "Breakout Momentum"],
    "ETF": ["rs-breakout-scout", "adx-trend-scout", "rsi-divergence-scout"],
    "FOREX": ["london-breakout-scout", "Breakout Momentum", "forex_zscore_200d_fade"],
}


# ----------------------------------------------------------------------------- helpers
def portfolio_daily(rows, buckets, initial=INITIAL):
    """Replicates analyze_top_strategies.simulate()'s portfolio equity and returns it."""
    if not buckets:
        return None, None
    w = 1.0 / len(buckets)
    cols = {}
    for cls, strat in buckets:
        b = rows[(rows["asset_class"] == cls) & (rows["strategy"] == strat)].sort_values("ts")
        if len(b) == 0:
            cols[(cls, strat)] = None
            continue
        v0 = initial * w
        eq = v0 * np.cumprod(1.0 + b["pnl_net_pct"].values / 100.0)
        s = pd.Series(eq, index=pd.DatetimeIndex(b["ts"]))
        s = s[~s.index.duplicated(keep="last")].sort_index()
        cols[(cls, strat)] = s
    series = [s for s in cols.values() if s is not None]
    if not series:
        return None, None
    start = min(s.index.min() for s in series)
    end = max(s.index.max() for s in series)
    idx = pd.date_range(start.normalize() - pd.Timedelta(days=1), end.normalize(), freq="D", tz="UTC")
    port = pd.Series(0.0, index=idx)
    for (cls, strat) in buckets:
        s = cols[(cls, strat)]
        v0 = initial * w
        if s is None:
            port += v0
            continue
        sd = s.copy()
        sd.index = sd.index.normalize()
        sd = sd[~sd.index.duplicated(keep="last")]
        port += sd.reindex(idx).ffill().fillna(v0)
    rets = port.pct_change().fillna(0.0)
    return port, rets


def path_stats(rets):
    """Metrics from a daily return array (first element is 0 by construction)."""
    r = np.asarray(rets[1:], dtype=float)
    if len(r) == 0:
        return {}
    nav = np.cumprod(1.0 + r)
    final = INITIAL * nav[-1]
    dd = (nav / np.maximum.accumulate(nav) - 1.0).min() * 100.0
    years = len(r) / 365.0
    cagr = (nav[-1] ** (1.0 / years) - 1.0) * 100.0 if nav[-1] > 0 else -100.0
    sd = r.std(ddof=1)
    sharpe = float(r.mean() / sd * math.sqrt(365)) if sd > 0 else None
    return {"final_1000": round(float(final), 2), "total_return_pct": round(float((nav[-1] - 1) * 100), 2),
            "max_drawdown_pct": round(float(dd), 2), "cagr_pct": round(float(cagr), 2),
            "sharpe_daily_x_sqrt365": round(sharpe, 4) if sharpe is not None else None, "days": int(len(r))}


def stationary_index(T, B, mean_block, rng):
    """Stationary bootstrap index matrix (B x T), block lengths geometric(1/mean_block)."""
    p = 1.0 / mean_block
    idx = np.empty((B, T), dtype=np.int32)
    for b in range(B):
        i = 0
        while i < T:
            st = int(rng.integers(T))
            L = int(rng.geometric(p))
            L = min(L, T - i)
            idx[b, i:i + L] = (st + np.arange(L)) % T
            i += L
        # end while
    return idx


def bootstrap_metrics(rets, B=BOOT_B, mean_block=BOOT_BLOCK, seed=SEED):
    r = np.asarray(rets[1:], dtype=float)
    T = len(r)
    point = path_stats(rets)
    if T < 5:
        return {"point": point, "bootstrap": None}
    rng = np.random.default_rng(seed)
    idx = stationary_index(T, B, mean_block, rng)
    rb = r[idx]                            # B x T
    nav = np.cumprod(1.0 + rb, axis=1)    # B x T
    finals = INITIAL * nav[:, -1]
    years = T / 365.0
    cagrs = (np.maximum(nav[:, -1], 1e-12) ** (1.0 / years) - 1.0) * 100.0
    runmax = np.maximum.accumulate(nav, axis=1)
    dds = ((nav / runmax) - 1.0).min(axis=1) * 100.0
    sd = rb.std(axis=1, ddof=1)
    sharpes = np.where(sd > 0, rb.mean(axis=1) / np.where(sd > 0, sd, 1.0) * math.sqrt(365), np.nan)
    out = {
        "point": point,
        "B": B, "mean_block_days": mean_block, "seed": seed,
        "final_1000_ci95": [round(float(np.percentile(finals, 2.5)), 2), round(float(np.percentile(finals, 97.5)), 2)],
        "cagr_pct_ci95": [round(float(np.percentile(cagrs, 2.5)), 2), round(float(np.percentile(cagrs, 97.5)), 2)],
        "max_drawdown_pct_ci95": [round(float(np.percentile(dds, 2.5)), 2), round(float(np.percentile(dds, 97.5)), 2)],
        "sharpe_ci95": [round(float(np.nanpercentile(sharpes, 2.5)), 4), round(float(np.nanpercentile(sharpes, 97.5)), 4)],
        "p_final_gt_1000": round(float((finals > INITIAL).mean()), 4),
        "p_cagr_gt_0": round(float((cagrs > 0).mean()), 4),
        "p_maxdd_worse_than_25pct": round(float((dds < -25.0).mean()), 4),
    }
    return out


def dsr(sr, T, skew, kurt_pearson, trial_srs, N):
    """Bailey & Lopez de Prado Deflated Sharpe Ratio (per-period SR, T obs, N trials)."""
    trial_srs = np.asarray(trial_srs, dtype=float)
    var_sr = float(np.var(trial_srs, ddof=1))
    sr0 = math.sqrt(var_sr) * ((1 - EULER) * ND.inv_cdf(1 - 1.0 / N) + EULER * ND.inv_cdf(1 - 1.0 / (N * math.e)))
    denom = math.sqrt(max(1e-12, 1 - skew * sr + (kurt_pearson - 1) / 4.0 * sr * sr))
    return float(ND.cdf((sr - sr0) * math.sqrt(T - 1) / denom)), float(sr0)


def cluster_t(g):
    """Naive t and close-date-clustered t of the mean net return.
    The cluster date is the ledger's own closed_at date string (EST market date)."""
    x = g["pnl_net_pct"].values.astype(float)
    n = len(x)
    mean = x.mean()
    sd = x.std(ddof=1) if n > 1 else 0.0
    naive_t = mean / (sd / math.sqrt(n)) if sd > 0 else None
    dates = g["closed_at"].astype(str).str.slice(0, 10).values
    resid = pd.Series(x - mean).groupby(dates).sum()
    G = len(resid)
    if G > 1:
        var_mean = (G / (G - 1.0)) * float((resid ** 2).sum()) / (n * n)
        cl_t = mean / math.sqrt(var_mean) if var_mean > 0 else None
    else:
        cl_t = None
    return naive_t, cl_t, G


def ols_alpha(y, x):
    """OLS y = a + b x. Returns alpha (annualised), t(alpha), beta, R2."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    m = np.isfinite(y) & np.isfinite(x)
    y, x = y[m], x[m]
    n = len(y)
    if n < 30:
        return None
    X = np.column_stack([np.ones(n), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = n - 2
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    se_a = math.sqrt(cov[0, 0])
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float(resid @ resid) / ss_tot if ss_tot > 0 else None
    return {"n_days": int(n), "alpha_ann_pct": round(float(beta[0]) * 365 * 100, 2),
            "t_alpha": round(float(beta[0] / se_a), 3) if se_a > 0 else None,
            "beta": round(float(beta[1]), 3), "r2": round(float(r2), 3) if r2 is not None else None}


def bucket_daily_returns(rows, cls, strat, idx):
    """Daily returns (0 on non-trade days) for one bucket on the given date index."""
    b = rows[(rows["asset_class"] == cls) & (rows["strategy"] == strat)]
    r = pd.Series(0.0, index=idx)
    if len(b) == 0:
        return r
    d = b.assign(day=b["ts"].dt.normalize()).groupby("day")["pnl_net_pct"].apply(lambda x: (1 + x / 100.0).prod() - 1.0)
    return r.add(d, fill_value=0.0).reindex(idx).fillna(0.0)


def pbo_cscv(R, S=16):
    """Probability of Backtest Overfitting via CSCV (Bailey et al. 2016).
    R: T x N matrix of daily returns. Returns (pbo, n_splits)."""
    T, N = R.shape
    if T < S * 2:
        return None, 0
    bsize = T // S
    blocks = [R[i * bsize:(i + 1) * bsize] for i in range(S)]
    sums = np.array([b.sum(axis=0) for b in blocks])          # S x N
    sq = np.array([(b * b).sum(axis=0) for b in blocks])     # S x N
    n_half = bsize * (S // 2)
    logits = []
    for comb in combinations(range(S), S // 2):
        mask = np.zeros(S, dtype=bool)
        mask[list(comb)] = True
        m_is = sums[mask].sum(axis=0) / n_half
        v_is = sq[mask].sum(axis=0) / n_half - m_is ** 2
        sr_is = m_is / np.sqrt(np.maximum(v_is, 1e-30))
        m_oos = sums[~mask].sum(axis=0) / n_half
        v_oos = sq[~mask].sum(axis=0) / n_half - m_oos ** 2
        sr_oos = m_oos / np.sqrt(np.maximum(v_oos, 1e-30))
        best = int(np.argmax(sr_is))
        rank = (1 + int((sr_oos > sr_oos[best]).sum())) / (N + 1)
        logits.append(math.log(rank / (1 - rank)))
    logits = np.array(logits)
    return float((logits <= 0).mean()), int(len(logits))


def white_reality_check(R, B=RC_B, mean_block=BOOT_BLOCK, seed=SEED):
    """White's Reality Check p-value on daily mean returns (H0: best strategy has mean <= 0)."""
    T, N = R.shape
    rng = np.random.default_rng(seed)
    mus = R.mean(axis=0)
    V = math.sqrt(T) * float(mus.max())
    stat_b = []
    chunk = 200
    done = 0
    while done < B:
        b = min(chunk, B - done)
        idx = stationary_index(T, b, mean_block, rng)
        means = R[idx].mean(axis=1)          # b x N
        stat_b.append(math.sqrt(T) * (means - mus).max(axis=1))
        done += b
    stat_b = np.concatenate(stat_b)
    p = (1 + int((stat_b >= V).sum())) / (B + 1)
    return {"B": B, "mean_block_days": mean_block, "best_strategy": None,
            "best_mean_daily_pct": round(float(mus.max()) * 100, 4), "V": round(float(V), 4),
            "p_value": round(float(p), 4)}


# ----------------------------------------------------------------------------- benchmarks / TSMOM
def load_benchmarks(path):
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    close = df.pivot(index="date", columns="symbol", values="close")
    open_ = df.pivot(index="date", columns="symbol", values="open")
    cal = close["SPY"].dropna().index
    return open_.reindex(cal), close.reindex(cal), cal


def run_tsmom(O, C, kind, cost_bps=5.0, start="2010-01-01"):
    """Monthly rebalance (signal at month-end close, execution at next open).
    kind: tsmom_ew | tsmom_vol | sma10m | xsmom_top3. Returns daily equity Series."""
    assets = list(C.columns)
    pos = {d: i for i, d in enumerate(C.index)}
    me = pd.Series(C.index, index=C.index).groupby([C.index.year, C.index.month]).last().values
    me = pd.DatetimeIndex(me)
    rets = C.pct_change()
    vol20 = rets.rolling(20).std() * math.sqrt(252)
    ret12 = C / C.shift(252) - 1
    sma200 = C.rolling(200).mean()
    ret1m = C / C.shift(21) - 1
    idx = C.index[C.index >= pd.Timestamp(start)]
    eq_series = pd.Series(index=idx, dtype=float)
    cur_val = 1.0
    w_prev = pd.Series(0.0, index=assets)
    exec_days = sorted({pos[r] + 1 for r in me if r >= pd.Timestamp(start) and pos.get(r, -1) + 1 < len(C)})
    if not exec_days or exec_days[0] < pos[idx[0]]:
        exec_days = [e for e in exec_days if e > pos[idx[0]]]
    for k, ei in enumerate(exec_days):
        e = C.index[ei]
        r = C.index[ei - 1]
        w = pd.Series(0.0, index=assets)
        if kind == "tsmom_ew":
            sig = ret12.loc[r] > 0
            if sig.any():
                w[sig] = 1.0 / sig.sum()
        elif kind == "tsmom_vol":
            sig = (ret12.loc[r] > 0) & vol20.loc[r].notna() & (vol20.loc[r] > 0)
            if sig.any():
                iv = 1.0 / vol20.loc[r][sig]
                w[sig] = iv / iv.sum()
        elif kind == "sma10m":
            sig = (C.loc[r] > sma200.loc[r]) & sma200.loc[r].notna()
            if sig.any():
                w[sig] = 1.0 / sig.sum()
        elif kind == "xsmom_top3":
            m = ret1m.loc[r].dropna().sort_values(ascending=False).head(3)
            m = m[m > 0]
            if len(m):
                w[m.index] = 1.0 / len(m)
        turnover = float((w - w_prev).abs().sum())
        next_ei = exec_days[k + 1] if k + 1 < len(exec_days) else len(C) - 1
        days = C.index[ei:next_ei + 1]
        base_open = O.loc[e]
        for j, dt in enumerate(days):
            px = O.loc[dt] if (j == len(days) - 1 and k + 1 < len(exec_days)) else C.loc[dt]
            growth = float((w * (px / base_open)).sum() + (1.0 - w.sum()))
            eq_series.loc[dt] = cur_val * growth
        cur_val = cur_val * float((w * (O.loc[C.index[next_ei]] / base_open)).sum() + (1.0 - w.sum())) * (1.0 - cost_bps / 10000.0 * turnover)
        w_prev = w
    return eq_series.dropna()


def equity_stats(s):
    r = s.pct_change().dropna()
    years = (s.index[-1] - s.index[0]).days / 365.25
    total = (s.iloc[-1] / s.iloc[0] - 1) * 100
    cagr = ((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1) * 100 if s.iloc[-1] > 0 else -100.0
    dd = (s / s.cummax() - 1).min() * 100
    sd = r.std(ddof=1)
    sh = float(r.mean() / sd * math.sqrt(252)) if sd > 0 else None
    return {"total_pct": round(float(total), 2), "cagr_pct": round(float(cagr), 2),
            "max_drawdown_pct": round(float(dd), 2),
            "sharpe_daily_x_sqrt252": round(sh, 3) if sh is not None else None, "days": int(len(r))}


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=os.path.join(HERE, "resolved_closed_picks_net.json"))
    ap.add_argument("--results", default=os.path.join(HERE, "results.json"))
    ap.add_argument("--benchmarks", default=os.path.join(HERE, "benchmarks_daily.csv.gz"))
    ap.add_argument("--out", default=os.path.join(HERE, "remediation_results.json"))
    args = ap.parse_args()

    meta, df = base.load(args.ledger)
    san = df[df["sanitized"]].copy()
    res = json.load(open(args.results, encoding="utf-8"))
    O, C, cal = load_benchmarks(args.benchmarks)

    out = {"meta": {"ledger_rows": int(len(df)), "sanitized_rows": int(len(san)),
                      "ledger_generated_at": meta.get("generated_at"),
                      "rows_sha256": meta.get("rows_sha256"),
                      "results_file": os.path.basename(args.results),
                      "benchmarks_file": os.path.basename(args.benchmarks),
                      "seed": SEED, "bootstrap_B": BOOT_B, "bootstrap_mean_block_days": BOOT_BLOCK}}

    # ---------------------------------------------------------------- 1. data integrity
    di = {}
    di["ledger_counts"] = meta.get("counts")
    di["cost_model"] = meta.get("cost_model")
    di["consistency"] = {
        "max_abs_pnl_pct_minus_pnl_gross_pct": round(float((df["pnl_pct"] - df["pnl_gross_pct"]).abs().max()), 6),
        "max_abs_cost_implied_minus_cost_bps": round(float(((df["pnl_gross_pct"] - df["pnl_net_pct"]) - df["cost_bps"] / 100.0).abs().max()), 8),
        "won_true_but_net_le_0": int(((df["won"]) & (df["pnl_net_pct"] <= 0)).sum()),
        "lost_true_but_net_gt_0": int(((df["lost"]) & (df["pnl_net_pct"] > 0)).sum()),
        "distinct_exit_reason_strings": int(df["exit_reason"].nunique()),
        "duplicate_ids": int(df["id"].duplicated().sum()),
        "duplicate_join_keys": int(df["join_key"].duplicated().sum()),
    }
    outl = df[~df["sanitized"]]
    di["outlier_rule"] = {"rule": f"drop pnl_net_pct > {base.SANITIZE_HI} or < {base.SANITIZE_LO}",
                            "dropped_rows": int(len(outl)),
                            "positive_rows": int((outl["pnl_net_pct"] > 0).sum()),
                            "positive_sum_pct": round(float(outl.loc[outl["pnl_net_pct"] > 0, "pnl_net_pct"].sum()), 2),
                            "negative_rows": int((outl["pnl_net_pct"] < 0).sum()),
                            "negative_sum_pct": round(float(outl.loc[outl["pnl_net_pct"] < 0, "pnl_net_pct"].sum()), 2),
                            "critique": "outcome-based rule; a production ledger should reject these rows at ingestion with a price-jump/exchange-OHLC sanity check"}
    susp = []
    for sname in ["MomentumEMA", "penny_stock_picks", "unknown"]:
        g = df[df["strategy"] == sname]
        if len(g) == 0:
            continue
        susp.append({"strategy": sname, "n": int(len(g)),
                      "in_sanitized": int(len(san[san["strategy"] == sname])),
                      "classes": g["asset_class"].value_counts().to_dict(),
                      "win_rate_pct": round(float(g["won"].mean() * 100), 2),
                      "mean_net_pct": round(float(g["pnl_net_pct"].mean()), 2),
                      "sum_net_pct": round(float(g["pnl_net_pct"].sum()), 2),
                      "distinct_days": int(g["ts"].dt.strftime("%Y-%m-%d").nunique()),
                      "first": str(g["ts"].min()), "last": str(g["ts"].max())})
    di["suspicious_strategies"] = susp
    di["ingestion_guard_recommended"] = (
        "reject a row at ingestion when |pnl_gross_pct| > 50 or when the implied exit price "
        "= entry_price*(1+pnl_gross_pct/100) differs from the exchange close for that symbol at "
        "the exit timestamp by more than 20%; log symbol, side, entry, exit, and the exchange close. "
        "Do not drop rows by pnl bucket after the fact.")
    out["data_integrity"] = di

    # ---------------------------------------------------------------- 2. selection-aware stats
    ranking = res["ranking"]["sanitized_n_ge_30"]
    rows_stats = []
    for x in ranking:
        cls, strat = x["asset_class"], x["strategy"]
        g = san[(san["asset_class"] == cls) & (san["strategy"] == strat)].sort_values("ts")
        naive_t, cl_t, G = cluster_t(g)
        dates = g["closed_at"].astype(str).str.slice(0, 10)
        days = int(dates.nunique())
        span = int((pd.to_datetime(dates).max() - pd.to_datetime(dates).min()).days) + 1
        months = int(pd.to_datetime(dates).dt.strftime("%Y-%m").nunique())
        rows_stats.append({
            "asset_class": cls, "strategy": strat, "n": int(len(g)),
            "mean_pct": round(float(g["pnl_net_pct"].mean()), 4),
            "sum_pct": round(float(g["pnl_net_pct"].sum()), 2),
            "wr_pct": round(float(g["won"].mean() * 100), 2),
            "best_pct": round(float(g["pnl_net_pct"].max()), 2),
            "worst_pct": round(float(g["pnl_net_pct"].min()), 2),
            "best_trade_share_of_sum_pct": round(float(g["pnl_net_pct"].max() / g["pnl_net_pct"].sum() * 100), 1) if g["pnl_net_pct"].sum() > 0 else None,
            "naive_t": round(float(naive_t), 3) if naive_t is not None else None,
            "clustered_t": round(float(cl_t), 3) if cl_t is not None else None,
            "distinct_days": days, "span_days": span, "months": months,
            "closes_per_active_day": round(len(g) / max(days, 1), 2),
            "closes_per_span_day": round(len(g) / max(span, 1), 2),
            "first": str(g["closed_at"])[:10], "last": str(g["closed_at"])[:10],
        })
    out["selection_stats"] = rows_stats
    gated = [r for r in rows_stats if (r["naive_t"] or -9) >= 3.0 and r["distinct_days"] >= 30 and r["months"] >= 6]
    out["selection_gates"] = {
        "n_eligible": len(rows_stats),
        "n_distinct_days_ge_30": sum(1 for r in rows_stats if r["distinct_days"] >= 30),
        "n_months_ge_6": sum(1 for r in rows_stats if r["months"] >= 6),
        "n_naive_t_ge_3": sum(1 for r in rows_stats if (r["naive_t"] or -9) >= 3.0),
        "n_clustered_t_ge_3": sum(1 for r in rows_stats if (r["clustered_t"] or -9) >= 3.0),
        "n_pass_conjunctive_t3_days30_months6": len(gated),
        "passing": [f"{r['asset_class']}::{r['strategy']}" for r in gated],
        "harvey_liu_zhu_hurdle_t": 3.0,
    }

    # daily returns matrix for the 36 eligible buckets
    idx_all = pd.date_range(san["ts"].min().normalize(), san["ts"].max().normalize(), freq="D", tz="UTC")
    cols = {}
    for r in rows_stats:
        key = f"{r['asset_class']}::{r['strategy']}"
        cols[key] = bucket_daily_returns(san, r["asset_class"], r["strategy"], idx_all)
    R = pd.DataFrame(cols, index=idx_all)
    keys = list(R.columns)
    Rm = R.values

    # DSR
    sr_trials = []
    for k in keys:
        s = R[k].values
        sd = s.std(ddof=1)
        sr_trials.append(s.mean() / sd if sd > 0 else 0.0)
    sr_trials = np.array(sr_trials)
    dsr_rows = {}
    for k in keys:
        s = R[k].values
        sr = s.mean() / s.std(ddof=1) if s.std(ddof=1) > 0 else 0.0
        skew = float(pd.Series(s).skew())
        kurt = float(pd.Series(s).kurtosis() + 3.0)
        d36, sr0_36 = dsr(sr, len(s), skew, kurt, sr_trials, len(keys))
        d296, sr0_296 = dsr(sr, len(s), skew, kurt, sr_trials, 296)
        dsr_rows[k] = {"daily_sharpe": round(float(sr), 5), "T": int(len(s)), "skew": round(skew, 3),
                        "kurtosis_pearson": round(kurt, 3), "sr0_N36": round(sr0_36, 5), "dsr_N36": round(d36, 4),
                        "sr0_N296": round(sr0_296, 5), "dsr_N296": round(d296, 4)}
    out["dsr"] = {"N_trials_eligible": len(keys), "N_trials_estate_hub": 296,
                   "method": "Bailey & Lopez de Prado Deflated Sharpe Ratio on daily bucket returns (0 on non-trade days), variance of trial SRs from the 36 eligible buckets",
                   "per_bucket": dsr_rows,
                   "n_dsr_ge_095_N36": sum(1 for v in dsr_rows.values() if v["dsr_N36"] >= 0.95),
                   "n_dsr_ge_095_N296": sum(1 for v in dsr_rows.values() if v["dsr_N296"] >= 0.95)}

    # PBO (CSCV S=16)
    pbo_val, pbo_splits = pbo_cscv(Rm, S=16)
    out["pbo_cscv"] = {"S": 16, "n_splits": pbo_splits, "n_strategies": len(keys), "T_days": int(len(idx_all)),
                         "pbo": round(pbo_val, 4) if pbo_val is not None else None,
                         "gate_pbo_le_0_10": (pbo_val is not None and pbo_val <= 0.10),
                         "note": "low PBO means the IS-best bucket tends to stay above the median OOS; it is not an edge test by itself"}

    # White Reality Check
    wrc = white_reality_check(Rm)
    best_key = keys[int(np.argmax(Rm.mean(axis=0)))]
    wrc["best_strategy"] = best_key
    out["white_reality_check"] = wrc

    # ---------------------------------------------------------------- 3-4. bootstrap + cost stress
    mixes = {
        "MIX top1 (4 classes)": [(c, TOP1[c]) for c in ["CRYPTO", "EQUITY", "ETF", "FOREX"]],
        "MIX top3 (4 classes)": [(c, s) for c in ["CRYPTO", "EQUITY", "ETF", "FOREX"] for s in TOP3[c]],
        "ETF top1": [("ETF", TOP1["ETF"])],
        "ETF top3": [("ETF", s) for s in TOP3["ETF"]],
        "EQUITY top1": [("EQUITY", TOP1["EQUITY"])],
        "EQUITY+ETF top1": [("EQUITY", TOP1["EQUITY"]), ("ETF", TOP1["ETF"])],
        "CRYPTO top1": [("CRYPTO", TOP1["CRYPTO"])],
    }
    # consistency check vs results.json
    scen_key = {"MIX top1 (4 classes)": "MIX top1 all eligible classes",
                 "MIX top3 (4 classes)": "MIX top3 all eligible classes",
                 "ETF top1": "ETF | top1 exclusive",
                 "ETF top3": "ETF | top3 exclusive",
                 "EQUITY top1": "EQUITY | top1 exclusive",
                 "CRYPTO top1": "CRYPTO | top1 exclusive"}
    consistency = {}
    for name, buckets in mixes.items():
        port, rets = portfolio_daily(san, buckets)
        k = scen_key.get(name)
        if k and k in res["scenarios"]:
            published = res["scenarios"][k]["final_1000"]
            consistency[name] = {"remediation_final_1000": round(float(port.iloc[-1]), 2), "results_json_final_1000": published,
                                  "match": round(float(port.iloc[-1]), 2) == published}
    out["consistency_vs_results_json"] = consistency

    boot = {}
    for name, buckets in mixes.items():
        port, rets = portfolio_daily(san, buckets)
        boot[name] = bootstrap_metrics(rets.values)
    wf_test = san[san["ts"] >= pd.Timestamp(base.WF_SPLIT, tz="UTC")]
    wf_buckets = [("ETF", TOP1["ETF"])]
    wf_port, wf_rets = portfolio_daily(wf_test, wf_buckets)
    boot["WF ETF top1 (>= 2026-10-01)"] = bootstrap_metrics(wf_rets.values)
    out["bootstrap_cis"] = boot

    cost_stress = {}
    for x in (1, 2, 3):
        rows_x = san.copy()
        extra = (x - 1) * (rows_x["pnl_gross_pct"] - rows_x["pnl_net_pct"])
        rows_x["pnl_net_pct"] = rows_x["pnl_net_pct"] - extra
        cs = {}
        for name, buckets in mixes.items():
            port, _ = portfolio_daily(rows_x, buckets)
            cs[name] = round(float(port.iloc[-1]), 2)
        cost_stress[f"{x}x"] = cs
    out["cost_stress_final_1000"] = cost_stress

    # ---------------------------------------------------------------- 5. benchmarks & alpha
    bench = {}
    spy_c = C["SPY"]
    for lab, a, b in [("ledger_period", str(san["ts"].min().date()), str(san["ts"].max().date())),
                       ("2024-01-01_to_2026-12-22", "2024-01-01", "2026-12-22"),
                       ("2010-01-01_to_2026-12-22", "2010-01-01", "2026-12-22")]:
        ss = spy_c[(spy_c.index >= a) & (spy_c.index <= b)]
        bench[lab] = {"start": str(ss.index[0].date()), "end": str(ss.index[-1].date()),
                       "SPY_total_pct": round(float((ss.iloc[-1] / ss.iloc[0] - 1) * 100), 2)}
        for sym in ["QQQ", "BTC-USD", "TLT"]:
            cs = C[sym][(C.index >= a) & (C.index <= b)].dropna()
            bench[lab][f"{sym}_total_pct"] = round(float((cs.iloc[-1] / cs.iloc[0] - 1) * 100), 2)
    out["benchmarks"] = bench

    # daily benchmark returns aligned to ledger idx (ledger ts are UTC; benchmark dates are naive trading days)
    idx_naive = idx_all.tz_convert(None)
    spy_ret = spy_c.pct_change().reindex(idx_naive).fillna(0.0)
    btc_ret = C["BTC-USD"].pct_change().reindex(idx_naive).fillna(0.0)
    alpha = {}
    for name, buckets in mixes.items():
        port, rets = portfolio_daily(san, buckets)
        r_al = rets.reindex(idx_all).fillna(0.0).values
        alpha[name] = {"vs_SPY": ols_alpha(r_al, spy_ret.values)}
        if name == "CRYPTO top1":
            alpha[name]["vs_BTC"] = ols_alpha(r_al, btc_ret.values)
    out["benchmark_alpha_daily_ols"] = alpha

    # ---------------------------------------------------------------- 6. recommended mixes / verdicts
    wf_sc = res["walk_forward"]["scenarios"]
    wf_map = {"ETF top1": "WF ETF | top1", "EQUITY top1": "WF EQUITY | top1", "CRYPTO top1": "WF CRYPTO | top1",
               "MIX top1 (4 classes)": "WF MIX top1 (train classes)", "MIX top3 (4 classes)": "WF MIX top3 (train classes)",
               "EQUITY+ETF top1": None, "ETF top3": None}
    rec = {}
    for name in ["ETF top1", "ETF top3", "EQUITY top1", "EQUITY+ETF top1", "MIX top1 (4 classes)", "MIX top3 (4 classes)"]:
        buckets = mixes[name]
        port, rets = portfolio_daily(san, buckets)
        b = boot[name]
        wfk = wf_map.get(name)
        wf_item = wf_sc.get(wfk) if wfk else None
        rec[name] = {
            "buckets": [f"{c}::{s}" for c, s in buckets],
            "in_sample": b["point"], "bootstrap": {k: b[k] for k in ["final_1000_ci95", "cagr_pct_ci95", "max_drawdown_pct_ci95", "sharpe_ci95", "p_final_gt_1000", "p_cagr_gt_0", "p_maxdd_worse_than_25pct"]},
            "cost_stress_final_1000": {"1x": cost_stress["1x"][name], "2x": cost_stress["2x"][name], "3x": cost_stress["3x"][name]},
            "walk_forward": ({"label": wfk, "n_trades": wf_item.get("n_trades"), "final_1000": wf_item.get("final_1000"),
                               "total_return_pct": wf_item.get("total_return_pct"), "max_drawdown_pct": wf_item.get("max_drawdown_pct")} if wf_item else None),
        }
    out["recommended_mixes"] = rec

    # ---------------------------------------------------------------- 7. multi-fold walk-forward
    folds = [
        ("fold1", "2026-07-01", "2026-09-01"),
        ("fold2", "2026-09-01", "2026-11-01"),
        ("fold3", "2026-11-01", "2026-12-23"),
    ]
    mf = {}
    for label, split, end in folds:
        tr = san[san["ts"] < pd.Timestamp(split, tz="UTC")]
        te = san[(san["ts"] >= pd.Timestamp(split, tz="UTC")) & (san["ts"] < pd.Timestamp(end, tz="UTC"))]
        if len(tr) == 0 or len(te) == 0:
            mf[label] = {"status": "EMPTY", "split": split, "end": end}
            continue
        rk = base.rank(tr)
        s1 = base.select(rk, 1)
        s3 = base.select(rk, 3)
        classes = [c for c in base.CLASS_ORDER if c in s1]
        item = {"split": split, "end": end, "train_rows": int(len(tr)), "test_rows": int(len(te)),
                "eligible_classes": classes, "selections_top1": {c: s1[c][0] for c in classes},
                "selections_top3": {c: s3[c] for c in classes}, "scenarios": {}}
        for c in classes:
            item["scenarios"][f"{c} top1"] = base.simulate(te, [(c, s1[c][0])])
            item["scenarios"][f"{c} top3"] = base.simulate(te, [(c, s) for s in s3[c]])
        if classes:
            item["scenarios"]["MIX top1"] = base.simulate(te, [(c, s1[c][0]) for c in classes])
            item["scenarios"]["MIX top3"] = base.simulate(te, [(c, s) for c in classes for s in s3[c]])
        compact = {}
        for k, v in item["scenarios"].items():
            compact[k] = {"n_trades": v.get("n_trades"), "final_1000": v.get("final_1000"),
                           "total_return_pct": v.get("total_return_pct"), "max_drawdown_pct": v.get("max_drawdown_pct"),
                           "sharpe_annualized": v.get("sharpe_annualized")}
        item["scenarios"] = compact
        mf[label] = item
    out["multi_fold_walk_forward"] = mf
    # compounded product across the 3 folds (each fold re-selected on its own train side)
    fold_summary = {}
    for sc in ["MIX top1", "MIX top3", "ETF top1", "ETF top3", "EQUITY top1", "CRYPTO top1"]:
        vals = []
        for label, _, _ in folds:
            it = mf.get(label) or {}
            v = (it.get("scenarios") or {}).get(sc)
            vals.append(v.get("final_1000") if v else None)
        if all(v is not None for v in vals):
            prod = 1.0
            for v in vals:
                prod *= v / 1000.0
            fold_summary[sc] = {"fold_finals_1000": vals, "compounded_final_1000": round(1000 * prod, 2),
                                  "compounded_return_pct": round((prod - 1) * 100, 2),
                                  "positive_folds": int(sum(1 for v in vals if v > 1000))}
    out["multi_fold_summary"] = fold_summary

    # ---------------------------------------------------------------- 8. research-backed rules on raw OHLCV
    etfs = [a for a in ETFS if a in C.columns]
    Oe, Ce = O[etfs], C[etfs]
    rb = {"universe": etfs, "bars": "daily OHLC, yfinance auto_adjust=True",
          "rules": {}, "benchmarks": {}}
    for kind in ["tsmom_ew", "tsmom_vol", "sma10m", "xsmom_top3"]:
        s = run_tsmom(Oe, Ce, kind, cost_bps=5.0)
        rb["rules"][kind] = {}
        for lab, a, b in [("full_2010_2026", "2010-01-01", "2026-12-22"),
                           ("is_2010_2023", "2010-01-01", "2023-12-31"),
                           ("oos_2024_2026", "2024-01-01", "2026-12-22"),
                           ("ledger_window", str(san["ts"].min().date()), str(san["ts"].max().date()))]:
            ss = s[(s.index >= a) & (s.index <= b)]
            rb["rules"][kind][lab] = equity_stats(ss) if len(ss) > 2 else None
    # 10 bps sensitivity for tsmom_ew
    s10 = run_tsmom(Oe, Ce, "tsmom_ew", cost_bps=10.0)
    ss = s10[(s10.index >= "2010-01-01") & (s10.index <= "2026-12-22")]
    rb["rules"]["tsmom_ew_10bps_full"] = equity_stats(ss)
    for sym in ["SPY", "QQQ"]:
        rb["benchmarks"][sym] = {}
        for lab, a, b in [("full_2010_2026", "2010-01-01", "2026-12-22"),
                           ("is_2010_2023", "2010-01-01", "2023-12-31"),
                           ("oos_2024_2026", "2024-01-01", "2026-12-22"),
                           ("ledger_window", str(san["ts"].min().date()), str(san["ts"].max().date()))]:
            ss = Ce[sym][(Ce.index >= a) & (Ce.index <= b)]
            rb["benchmarks"][sym][lab] = equity_stats(ss)
    # equal-weight 12-ETF buy and hold, monthly rebalanced
    ew = (Ce.pct_change().mean(axis=1)).fillna(0.0)
    ew_eq = (1 + ew).cumprod()
    rb["benchmarks"]["EW_12ETF"] = {}
    for lab, a, b in [("full_2010_2026", "2010-01-01", "2026-12-22"),
                       ("is_2010_2023", "2010-01-01", "2023-12-31"),
                       ("oos_2024_2026", "2024-01-01", "2026-12-22"),
                       ("ledger_window", str(san["ts"].min().date()), str(san["ts"].max().date()))]:
        ss = ew_eq[(ew_eq.index >= a) & (ew_eq.index <= b)]
        rb["benchmarks"]["EW_12ETF"][lab] = equity_stats(ss)
    rb["notes"] = ("Monthly rebalance: signal on month-end close, execution at next trading day open, "
                    "5 bps per side on turnover (10 bps sensitivity for tsmom_ew). No leverage; uninvested cash earns 0%. "
                    "12 ETFs all listed before 2010 (point-in-time universe, but they are survivors of 2010 so delisted ETFs are absent). "
                    "BTC-USD/ETH-USD are in benchmarks_daily.csv.gz but excluded from the rule universe because their history starts in 2014/2017.")
    out["research_backed_rules"] = rb

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, default=str)
    print("wrote", args.out)
    print("consistency:", json.dumps(out["consistency_vs_results_json"]))
    print("gates:", json.dumps(out["selection_gates"]))
    print("dsr n>=0.95:", out["dsr"]["n_dsr_ge_095_N36"], out["dsr"]["n_dsr_ge_095_N296"])
    print("pbo:", out["pbo_cscv"]["pbo"], "splits", out["pbo_cscv"]["n_splits"])
    print("white RC:", json.dumps(out["white_reality_check"]))
    for k, v in out["bootstrap_cis"].items():
        print(f"BOOT {k:32s} point {v['point'].get('final_1000')} CI {v.get('final_1000_ci95')} P(>1000) {v.get('p_final_gt_1000')} P(CAGR>0) {v.get('p_cagr_gt_0')} P(DD<-25%) {v.get('p_maxdd_worse_than_25pct')}")
    for k, v in out["cost_stress_final_1000"].items():
        print("COST", k, v)
    for k, v in out["benchmarks"].items():
        print("BENCH", k, v)
    for k, v in out["benchmark_alpha_daily_ols"].items():
        print("ALPHA", k, v)
    for k, v in out["multi_fold_walk_forward"].items():
        print("FOLD", k, v.get("split"), v.get("end"), "train", v.get("train_rows"), "test", v.get("test_rows"), "classes", v.get("eligible_classes"))
        for sk, sv in (v.get("scenarios") or {}).items():
            print("     ", sk, sv)
    print("FOLD SUMMARY", json.dumps(out["multi_fold_summary"]))
    for k, v in out["research_backed_rules"]["rules"].items():
        print("RULE", k, v if k.startswith("tsmom_ew_10bps") else {kk: vv for kk, vv in v.items()})
    for k, v in out["research_backed_rules"]["benchmarks"].items():
        print("RBENCH", k, v)


if __name__ == "__main__":
    main()
