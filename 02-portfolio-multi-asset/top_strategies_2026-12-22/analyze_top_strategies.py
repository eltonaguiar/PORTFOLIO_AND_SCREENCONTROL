#!/usr/bin/env python3
"""Top strategies per asset class -> what a $1,000 / $5,000 book would be worth.

Input (downloaded 2026-12-22 14:15 EST / 19:15 UTC):
    https://findtorontoevents.ca/audit/data/resolved_closed_picks_net.json
    audit.canonical.v1, generated_at 2026-12-22T17:02:24Z, 8,457 closed picks
    (rows_sha256 aadd531536e01b16e3f997fb27843baa188d4b67062161c523ee2ca55d7314d4)
    Net returns already include the ledger cost model
    (CRYPTO 9.97bp, EQUITY/ETF/BOND 5bp, FOREX 2bp, COMMODITY/FUTURES 15bp, MUTUAL_FUND 8bp).

Model
-----
* Every strategy bucket is traded with its full allocated capital, one trade at a time,
  in closed_at order, fully compounded:  V <- V * (1 + pnl_net_pct/100).
* Exclusive = one class only. Top-1 = 1 bucket. Top-3 = 3 buckets, equal weight.
* Mix = one bucket per selected (class, strategy); equal weight across ALL buckets
  (e.g. top-1 x 4 classes = 25% each; top-3 x 4 classes = 12 x 8.33%).
  Portfolio equity on any date = sum of the buckets' last-known equity.
* Daily equity is forward-filled over calendar days (UTC) and the Sharpe is
  mean(daily return)/std(daily return, ddof=1) * sqrt(365).
* Selection: strategies ranked by cumulative net PnL% (sum of pnl_net_pct) inside the
  class, with an eligibility gate of n >= 30 closed trades. Ranking + trading use the
  same period (in-sample). A walk-forward variant (rank on < 2026-10-01, trade >= 2026-10-01)
  is reported as the out-of-sample check.

Usage:
    python analyze_top_strategies.py [--ledger resolved_closed_picks_net.json] [--out results.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import pandas as pd

MIN_N = 30
SANITIZE_HI = 50.0   # drop rows with net pnl > +50% (price-scale corruption in source data)
SANITIZE_LO = -30.0  # drop rows with net pnl < -30%
INITIAL = 1000.0
WF_SPLIT = "2026-10-01"
CLASS_ORDER = ["CRYPTO", "EQUITY", "ETF", "FOREX", "BOND", "COMMODITY", "FUTURES"]


def parse_ts(s):
    s = str(s)
    if s.endswith(" EST"):
        return pd.Timestamp(s[:-4]).tz_localize("America/New_York").tz_convert("UTC")
    t = pd.Timestamp(s)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return t.tz_convert("UTC")


def load(ledger_path):
    d = json.load(open(ledger_path, encoding="utf-8"))
    df = pd.DataFrame(d["rows"])
    df["ts"] = df["closed_at"].map(parse_ts)
    df["sanitized"] = ~((df["pnl_net_pct"] > SANITIZE_HI) | (df["pnl_net_pct"] < SANITIZE_LO))
    return d, df


def rank(rows, min_n=MIN_N, metric="total"):
    out = []
    for cls, g in rows.groupby("asset_class"):
        st = g.groupby("strategy").agg(
            n=("pnl_net_pct", "size"),
            total=("pnl_net_pct", "sum"),
            mean=("pnl_net_pct", "mean"),
            wr=("won", "mean"),
            pf=("pnl_net_pct", lambda x: (x[x > 0].sum() / abs(x[x <= 0].sum())) if (x <= 0).any() and x[x > 0].sum() > 0 else (math.inf if x[x > 0].sum() > 0 else 0.0)),
            first=("ts", "min"), last=("ts", "max"),
        )
        st = st[st["n"] >= min_n].sort_values([metric, "n"], ascending=[False, False])
        for strat, r in st.iterrows():
            out.append({"asset_class": cls, "strategy": strat, **{k: (r[k] if k not in ("first", "last") else r[k].isoformat()) for k in st.columns}})
    return sorted(out, key=lambda x: (CLASS_ORDER.index(x["asset_class"]) if x["asset_class"] in CLASS_ORDER else 99, -x[metric], -x["n"]))


def select(ranking, k):
    by = {}
    for r in ranking:
        by.setdefault(r["asset_class"], [])
        if len(by[r["asset_class"]]) < k:
            by[r["asset_class"]].append(r["strategy"])
    return by


def simulate(rows, buckets, initial=INITIAL):
    """buckets: list of (asset_class, strategy). Equal weight across buckets."""
    if not buckets:
        return None
    w = 1.0 / len(buckets)
    cols = {}
    all_rets = []
    per_bucket = []
    for cls, strat in buckets:
        b = rows[(rows["asset_class"] == cls) & (rows["strategy"] == strat)].sort_values("ts")
        if len(b) == 0:
            per_bucket.append({"asset_class": cls, "strategy": strat, "n": 0, "final_at_1000": round(initial * w, 2), "final_at_5000": round(initial * w * 5, 2), "return_pct": 0.0, "sum_pnl_pct": 0.0})
            cols[f"{cls}||{strat}"] = None
            continue
        v0 = initial * w
        eq = v0 * np.cumprod(1.0 + b["pnl_net_pct"].values / 100.0)
        s = pd.Series(eq, index=pd.DatetimeIndex(b["ts"]))
        s = s[~s.index.duplicated(keep="last")].sort_index()
        cols[f"{cls}||{strat}"] = s
        all_rets.append(b["pnl_net_pct"].values)
        per_bucket.append({"asset_class": cls, "strategy": strat, "n": int(len(b)), "first": str(b["ts"].min()), "last": str(b["ts"].max()),
                            "final_at_1000": round(float(eq[-1] * (1000 / initial)), 2), "final_at_5000": round(float(eq[-1] * (5000 / initial)), 2),
                            "return_pct": round(float(eq[-1] / v0 - 1) * 100, 4),
                            "sum_pnl_pct": round(float(b["pnl_net_pct"].sum()), 4)})
    # combined daily equity
    series = [s for s in cols.values() if s is not None]
    if not series:
        return {"status": "NO_TRADES_IN_WINDOW", "n_buckets": len(buckets), "buckets": [f"{c}::{s}" for c, s in buckets],
                "n_trades": 0, "final_1000": initial, "final_5000": initial * 5, "total_return_pct": 0.0,
                "max_drawdown_pct": 0.0, "sharpe_annualized": None, "per_bucket": per_bucket}
    start = min(s.index.min() for s in series)
    end = max(s.index.max() for s in series)
    idx = pd.date_range(start.normalize() - pd.Timedelta(days=1), end.normalize(), freq="D", tz="UTC")
    port = pd.Series(0.0, index=idx)
    for (cls, strat) in buckets:
        s = cols[f"{cls}||{strat}"]
        v0 = initial * w
        if s is None:
            port += v0
            continue
        # value effective from the trade's day (and after)
        s_daily = s.copy()
        s_daily.index = s_daily.index.normalize()
        s_daily = s_daily[~s_daily.index.duplicated(keep="last")]
        ff = s_daily.reindex(idx).ffill().fillna(v0)
        port += ff
    rets = port.pct_change().dropna()
    sharpe = float(rets.mean() / rets.std(ddof=1) * math.sqrt(365)) if len(rets) > 1 and rets.std(ddof=1) > 0 else None
    dd = 1.0 - port / port.cummax()
    max_dd = float(dd.max() * 100)
    final = float(port.iloc[-1])
    days = max((end - start).days, 1)
    cagr = (final / initial) ** (365.0 / days) - 1 if final > 0 else -1.0
    all_r = np.concatenate(all_rets)
    wins = all_r[all_r > 0]
    losses = all_r[all_r <= 0]
    pf = float(wins.sum() / abs(losses.sum())) if len(losses) and losses.sum() != 0 and len(wins) else (math.inf if len(wins) else 0.0)
    # fixed stake (no compounding), equal weights
    fixed = initial + sum(w * initial * (pb["sum_pnl_pct"] / 100.0) for pb in per_bucket)
    # month-end milestones at $1,000 base
    me = port.resample("ME").last()
    milestones = {k.strftime("%Y-%m-%d"): round(float(v) / initial * 1000.0, 2) for k, v in me.items()}
    return {
        "buckets": [f"{c}::{s}" for c, s in buckets],
        "n_buckets": len(buckets),
        "n_trades": int(len(all_r)),
        "win_rate_pct": round(float((all_r > 0).mean() * 100), 2),
        "profit_factor": round(pf, 4) if pf != math.inf else "inf",
        "mean_trade_pct": round(float(all_r.mean()), 4),
        "best_trade_pct": round(float(all_r.max()), 4),
        "worst_trade_pct": round(float(all_r.min()), 4),
        "final_1000": round(final, 2),
        "final_5000": round(final * 5, 2),
        "total_return_pct": round((final / initial - 1) * 100, 2),
        "fixed_stake_1000": round(fixed, 2),
        "fixed_stake_5000": round(fixed * 5, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe_annualized": round(sharpe, 4) if sharpe is not None else None,
        "cagr_pct": round(cagr * 100, 2),
        "first_trade": str(start.date()),
        "last_trade": str(end.date()),
        "days": days,
        "month_end_1000": milestones,
        "per_bucket": per_bucket,
    }


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--ledger", default=os.path.join(here, "resolved_closed_picks_net.json"))
    ap.add_argument("--out", default=os.path.join(here, "results.json"))
    args = ap.parse_args()

    meta, df = load(args.ledger)
    san = df[df["sanitized"]].copy()
    out = {"input": {"file": os.path.basename(args.ledger), "schema": meta.get("schema"), "generated_at": meta.get("generated_at"),
                      "rows": int(len(df)), "rows_sanitized": int(len(san)), "rows_dropped_as_outliers": int(len(df) - len(san)),
                      "rows_sha256": meta.get("rows_sha256"), "cost_model": meta.get("cost_model"),
                      "period": [str(df["ts"].min().isoformat()), str(df["ts"].max().isoformat())],
                      "min_n": MIN_N, "sanitize_rule": f"drop pnl_net_pct > {SANITIZE_HI} or < {SANITIZE_LO}"},
           "class_counts": df["asset_class"].value_counts().to_dict(),
           "outliers": df[~df["sanitized"]][["id", "symbol", "asset_class", "strategy", "direction", "entry_price", "pnl_gross_pct", "pnl_net_pct", "closed_at", "exit_reason"]].to_dict("records"),
           "class_stats": {}, "ranking": {}, "scenarios": {}, "walk_forward": {}}

    for label, d in (("raw_all_rows", df), ("sanitized", san)):
        cs = {}
        for cls, g in d.groupby("asset_class"):
            wins = g.loc[g["pnl_net_pct"] > 0, "pnl_net_pct"].sum()
            losses = g.loc[g["pnl_net_pct"] <= 0, "pnl_net_pct"].sum()
            cs[cls] = {"n": int(len(g)), "win_rate_pct": round(float(g["won"].mean() * 100), 2), "mean_pct": round(float(g["pnl_net_pct"].mean()), 4),
                        "sum_pct": round(float(g["pnl_net_pct"].sum()), 2), "profit_factor": round(float(wins / abs(losses)), 4) if losses else None,
                        "best": round(float(g["pnl_net_pct"].max()), 2), "worst": round(float(g["pnl_net_pct"].min()), 2)}
        out["class_stats"][label] = cs

    # rankings: raw (no sanitize) and sanitized
    rank_raw = rank(df)
    rank_san = rank(san)
    out["ranking"]["sanitized_n_ge_30"] = rank_san
    out["ranking"]["raw_n_ge_30"] = rank_raw
    # raw, no n gate -> top 5 per class to show the small-n/corrupted ranks
    raw_top = {}
    for cls, g in df.groupby("asset_class"):
        st = g.groupby("strategy").agg(n=("pnl_net_pct", "size"), total=("pnl_net_pct", "sum"), mean=("pnl_net_pct", "mean"), wr=("won", "mean")).sort_values("total", ascending=False).head(5)
        raw_top[cls] = [{"strategy": s, "n": int(r["n"]), "total": round(float(r["total"]), 2), "mean": round(float(r["mean"]), 3), "wr": round(float(r["wr"]), 3)} for s, r in st.iterrows()]
    out["ranking"]["raw_ungated_top5"] = raw_top

    sel1 = select(rank_san, 1)
    sel3 = select(rank_san, 3)
    out["selection"] = {"top1_sanitized": sel1, "top3_sanitized": sel3}
    sel1_raw = select(rank_raw, 1)
    sel3_raw = select(rank_raw, 3)
    out["selection"]["top1_raw"] = sel1_raw
    out["selection"]["top3_raw"] = sel3_raw

    # exclusive scenarios
    scen = {}
    for cls in CLASS_ORDER:
        if cls in sel1:
            scen[f"{cls} | top1 exclusive"] = simulate(san, [(cls, sel1[cls][0])])
            scen[f"{cls} | top3 exclusive"] = simulate(san, [(cls, s) for s in sel3[cls]])
        else:
            g = san[san["asset_class"] == cls]
            scen[f"{cls} | top1 exclusive"] = {"status": "INSUFFICIENT_N", "n_trades_class": int(len(g)),
                                                  "max_n_strategy": int(g.groupby("strategy").size().max()) if len(g) else 0,
                                                  "best_ungated": out["ranking"]["raw_ungated_top5"].get(cls, [None])[0]}
            scen[f"{cls} | top3 exclusive"] = {"status": "INSUFFICIENT_N", "n_trades_class": int(len(g)),
                                                 "max_n_strategy": int(g.groupby("strategy").size().max()) if len(g) else 0}

    # mixes
    b1_all = [(c, sel1[c][0]) for c in CLASS_ORDER if c in sel1]
    b3_all = [(c, s) for c in CLASS_ORDER if c in sel3 for s in sel3[c]]
    pos_classes = [c for c in CLASS_ORDER if c in sel1 and san[(san["asset_class"] == c) & (san["strategy"] == sel1[c][0])]["pnl_net_pct"].sum() > 0]
    b1_pos = [(c, sel1[c][0]) for c in pos_classes]
    b3_pos = [(c, s) for c in pos_classes for s in sel3[c]]
    scen["MIX top1 all eligible classes"] = simulate(san, b1_all)
    scen["MIX top3 all eligible classes"] = simulate(san, b3_all)
    scen["MIX top1 positive classes only"] = simulate(san, b1_pos)
    scen["MIX top3 positive classes only"] = simulate(san, b3_pos)
    # baseline: whole book sequential + each class as a whole sequential
    scen["BASELINE whole book (all 8,457 rows, sequential)"] = simulate(san, [("__ALL__", "__ALL__")]) if False else None
    # whole book: manual
    book = san.sort_values("ts")
    v = INITIAL * np.cumprod(1.0 + book["pnl_net_pct"].values / 100.0)
    s = pd.Series(v, index=pd.DatetimeIndex(book["ts"]))
    s = s[~s.index.duplicated(keep="last")].sort_index()
    idx = pd.date_range(s.index.min().normalize() - pd.Timedelta(days=1), s.index.max().normalize(), freq="D", tz="UTC")
    port = s.copy(); port.index = port.index.normalize(); port = port[~port.index.duplicated(keep="last")].reindex(idx).ffill().fillna(INITIAL)
    r = port.pct_change().dropna()
    dd = 1.0 - port / port.cummax()
    scen["BASELINE whole book (all rows, sequential)"] = {
        "n_trades": int(len(book)), "win_rate_pct": round(float((book["pnl_net_pct"] > 0).mean() * 100), 2),
        "profit_factor": round(float(book.loc[book["pnl_net_pct"] > 0, "pnl_net_pct"].sum() / abs(book.loc[book["pnl_net_pct"] <= 0, "pnl_net_pct"].sum())), 4),
        "final_1000": round(float(port.iloc[-1]), 2), "final_5000": round(float(port.iloc[-1]) * 5, 2),
        "total_return_pct": round((float(port.iloc[-1]) / INITIAL - 1) * 100, 2), "max_drawdown_pct": round(float(dd.max() * 100), 2),
        "sharpe_annualized": round(float(r.mean() / r.std(ddof=1) * math.sqrt(365)), 4) if r.std(ddof=1) > 0 else None,
        "first_trade": str(s.index.min().date()), "last_trade": str(s.index.max().date())}
    for cls in CLASS_ORDER:
        g = san[san["asset_class"] == cls]
        if len(g):
            vv = INITIAL * np.cumprod(1.0 + g.sort_values("ts")["pnl_net_pct"].values / 100.0)
            scen[f"BASELINE class only: {cls}"] = {"n_trades": int(len(g)), "final_1000": round(float(vv[-1]), 2), "total_return_pct": round((float(vv[-1]) / INITIAL - 1) * 100, 2)}
    out["scenarios"] = scen

    # walk-forward: rank on < WF_SPLIT (sanitized), trade >= WF_SPLIT only
    tr = san[san["ts"] < pd.Timestamp(WF_SPLIT, tz="UTC")]
    te = san[san["ts"] >= pd.Timestamp(WF_SPLIT, tz="UTC")]
    rk_tr = rank(tr)
    s1_tr = select(rk_tr, 1)
    s3_tr = select(rk_tr, 3)
    wf = {"train_end": WF_SPLIT, "train_rows": int(len(tr)), "test_rows": int(len(te)),
          "ranking_train": rk_tr, "selection_top1": s1_tr, "selection_top3": s3_tr, "scenarios": {}}
    for cls in CLASS_ORDER:
        if cls in s1_tr:
            wf["scenarios"][f"WF {cls} | top1"] = simulate(te, [(cls, s1_tr[cls][0])])
            wf["scenarios"][f"WF {cls} | top3"] = simulate(te, [(cls, s) for s in s3_tr[cls]])
    b1 = [(c, s1_tr[c][0]) for c in CLASS_ORDER if c in s1_tr]
    b3 = [(c, s) for c in CLASS_ORDER if c in s3_tr for s in s3_tr[c]]
    wf["scenarios"]["WF MIX top1 (train classes)"] = simulate(te, b1)
    wf["scenarios"]["WF MIX top3 (train classes)"] = simulate(te, b3)
    # selection drift: which test-period strategies actually had n>0 among selected
    out["walk_forward"] = wf

    # sensitivity: rank by mean instead of total (sanitized)
    rk_mean = rank(san, metric="mean")
    out["sensitivity_top1_by_mean"] = select(rk_mean, 1)
    out["sensitivity_top3_by_mean"] = select(rk_mean, 3)
    s1m = select(rk_mean, 1)
    s3m = select(rk_mean, 3)
    out["sensitivity_scenarios"] = {}
    for cls in CLASS_ORDER:
        if cls in s1m:
            out["sensitivity_scenarios"][f"{cls} | top1 by mean"] = simulate(san, [(cls, s1m[cls][0])])
    out["sensitivity_scenarios"]["MIX top1 by mean (4 classes)"] = simulate(san, [(c, s1m[c][0]) for c in CLASS_ORDER if c in s1m])
    out["sensitivity_scenarios"]["MIX top3 by mean (4 classes)"] = simulate(san, [(c, s) for c in CLASS_ORDER if c in s3m for s in s3m[c]])

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), indent=1, default=str)
    print("wrote", args.out)
    print("\n=== selections (sanitized, n>=30, ranked by total net pnl) ===")
    for c in CLASS_ORDER:
        if c in sel1:
            print(f"{c}: top1={sel1[c][0]} | top3={sel3[c]}")
        else:
            print(f"{c}: no strategy with n>=30 (trades={len(san[san['asset_class']==c])})")
    print("\n=== scenarios ===")
    for k, v in scen.items():
        if v and "final_1000" in v:
            print(f"{k:58s} n={v.get('n_trades',0):5d} $1000->{v.get('final_1000')!s:>10} $5000->{v.get('final_5000')!s:>11} ret={v.get('total_return_pct')}% mdd={v.get('max_drawdown_pct')}% sharpe={v.get('sharpe_annualized')}")
        elif v:
            print(f"{k:58s} {v}")
    print("\n=== sensitivity: top-1 by mean per class ===")
    for k, v in s1m.items():
        print(f"   {k}: {v[0]}")
    for k, v in out["sensitivity_scenarios"].items():
        print(f"   {k:45s} n={v['n_trades']:5d} $1000->{v['final_1000']:>10} ret={v['total_return_pct']:>9}% mdd={v['max_drawdown_pct']:>6}% sharpe={v['sharpe_annualized']}")
    print("\n=== walk-forward test side (>= %s) ===" % WF_SPLIT)
    for k, v in wf["scenarios"].items():
        print(f"{k:45s} n={v.get('n_trades',0):5d} $1000->{v.get('final_1000')!s:>10} ret={v.get('total_return_pct')}% mdd={v.get('max_drawdown_pct')}% sharpe={v.get('sharpe_annualized')}")


if __name__ == "__main__":
    main()
