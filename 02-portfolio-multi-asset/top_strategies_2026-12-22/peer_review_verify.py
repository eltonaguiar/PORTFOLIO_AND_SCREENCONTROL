#!/usr/bin/env python3
"""Statistics requested by the 2026-12-22 peer review (DeepSeek / Qwen / Inception / Xiaomi MiMo).

Reads the same input snapshot as analyze_top_strategies.py and writes peer_review/verification.json:
  * per-trade t-stat, trading days, closes/day (overlap proxy), best-trade share, sum without best trade
  * ranking by cumulative sum vs mean vs geometric mean per trade
  * Sharpe at 252-day annualisation for EQUITY/ETF (vs 365 used in the main report)
  * data-integrity flags on strategies with implausible profiles (0% WR, 1-day bursts)
  * max drawdown recovery arithmetic

The ledger carries only closed_at (no entry timestamp), so trade concurrency cannot be measured
directly; closes/day is the available proxy.
"""
import json
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "resolved_closed_picks_net.json")
OUT = os.path.join(HERE, "peer_review", "verification.json")
MIN_N = 30
SANITIZE_HI = 50.0
SANITIZE_LO = -30.0

meta = json.load(open(LEDGER, encoding="utf-8"))
df = pd.DataFrame(meta["rows"])
df["sanitized"] = ~((df["pnl_net_pct"] > SANITIZE_HI) | (df["pnl_net_pct"] < SANITIZE_LO))
san = df[df["sanitized"]].copy()
san["day"] = san["closed_at"].astype(str).str.slice(0, 10)
res = json.load(open(os.path.join(HERE, "results.json"), encoding="utf-8"))
sel1 = res["selection"]["top1_sanitized"]
sel3 = res["selection"]["top3_sanitized"]
sc = res["scenarios"]

out = {"input": os.path.basename(LEDGER), "rows": len(df), "rows_sanitized": len(san),
       "has_entry_timestamp": any("entry" in c or "open" in c for c in df.columns if "price" not in c),
       "selected": {}, "ranking_by_metric": {}, "sharpe_252": {}, "data_integrity_flags": {},
       "recovery_from_drawdown": {}}

sel = [(c, s) for c in sel3 for s in sel3[c]]
for c, s in sel:
    g = san[(san["asset_class"] == c) & (san["strategy"] == s)]
    x = g["pnl_net_pct"].values
    n_days = g["day"].nunique()
    span = (pd.to_datetime(g["day"]).max() - pd.to_datetime(g["day"]).min()).days + 1
    out["selected"][f"{c}::{s}"] = {
        "n": int(len(x)), "first": g["day"].min(), "last": g["day"].max(),
        "mean_pct": round(float(x.mean()), 4), "std_pct": round(float(x.std(ddof=1)), 4),
        "t_stat_naive": round(float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), 3),
        "trading_days": int(n_days), "span_days": int(span), "closes_per_day": round(len(x) / span, 2),
        "best_trade_pct": round(float(x.max()), 2), "sum_pct": round(float(x.sum()), 2),
        "sum_without_best_pct": round(float(x.sum() - x.max()), 2),
        "best_trade_share_of_sum_pct": round(float(x.max() / x.sum() * 100), 1) if x.sum() > 0 else None,
        "worst_trade_pct": round(float(x.min()), 2),
    }

for cls, g in san.groupby("asset_class"):
    agg = g.groupby("strategy").agg(
        n=("pnl_net_pct", "size"), mean=("pnl_net_pct", "mean"), total=("pnl_net_pct", "sum"),
        geo=("pnl_net_pct", lambda v: float(np.exp(np.log1p(v / 100).mean()) - 1) * 100))
    agg = agg[agg["n"] >= MIN_N]
    if len(agg) == 0:
        continue
    out["ranking_by_metric"][cls] = {
        "total": list(agg.sort_values("total", ascending=False).index[:3]),
        "mean": list(agg.sort_values("mean", ascending=False).index[:3]),
        "geo_mean": list(agg.sort_values("geo", ascending=False).index[:3]),
        "n_eligible": int(len(agg)),
    }

for cls in ["EQUITY", "ETF", "FOREX"]:
    for k in (1, 3):
        key = f"{cls} | top{k} exclusive"
        s = sc.get(key)
        if s and s.get("sharpe_annualized") is not None:
            out["sharpe_252"][key] = {"sharpe_365": s["sharpe_annualized"],
                                         "sharpe_252": round(s["sharpe_annualized"] * math.sqrt(252 / 365), 3)}

for c, s in [("CRYPTO", "MomentumEMA"), ("EQUITY", "penny_stock_picks"), ("CRYPTO", "unknown")]:
    g = san[(san["asset_class"] == c) & (san["strategy"] == s)]
    if len(g):
        out["data_integrity_flags"][f"{c}::{s}"] = {
            "n": int(len(g)), "win_rate_pct": round(float((g["pnl_net_pct"] > 0).mean() * 100), 1),
            "mean_pct": round(float(g["pnl_net_pct"].mean()), 2), "sum_pct": round(float(g["pnl_net_pct"].sum()), 2),
            "trading_days": int(g["day"].nunique()), "first": g["day"].min(), "last": g["day"].max()}

for key, dd in [("EQUITY | top1 exclusive", sc["EQUITY | top1 exclusive"]["max_drawdown_pct"]),
                 ("CRYPTO | top1 exclusive", sc["CRYPTO | top1 exclusive"]["max_drawdown_pct"]),
                 ("MIX top1 all eligible classes", sc["MIX top1 all eligible classes"]["max_drawdown_pct"]),
                 ("MIX top3 all eligible classes", sc["MIX top3 all eligible classes"]["max_drawdown_pct"])]:
    out["recovery_from_drawdown"][key] = {"max_drawdown_pct": dd, "gain_needed_to_recover_pct": round((1 / (1 - dd / 100) - 1) * 100, 1)}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1)
print("wrote", OUT)
for k, v in out["selected"].items():
    print(f"{k:48s} n={v['n']:3d} t={v['t_stat_naive']:+.2f} days={v['trading_days']:2d} closes/day={v['closes_per_day']:5.2f} best_share={v['best_trade_share_of_sum_pct']}")
print("mean ranking:", {c: v['mean'][:1] for c, v in out["ranking_by_metric"].items()})
print("geo ranking:", {c: v['geo_mean'][:3] for c, v in out["ranking_by_metric"].items()})
print("sharpe252:", out["sharpe_252"])
print("flags:", out["data_integrity_flags"])
print("recovery:", out["recovery_from_drawdown"])
