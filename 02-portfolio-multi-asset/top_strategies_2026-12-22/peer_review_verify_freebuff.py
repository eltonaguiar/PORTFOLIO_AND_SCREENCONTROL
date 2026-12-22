#!/usr/bin/env python3
"""Independent re-verification of freebuff's report
`updates/2026-12-22-top-strategy-portfolio-sim.md` (gx10 local checkout,
posted on COMS as notes/2026-12-22/freebuff-buffy-top-strategy-portfolio-sim-1940Z).

Inputs (downloaded 2026-12-22 15:05 EST from
https://raw.githubusercontent.com/eltonaguiar/findtorontoevents_antigravity.ca/main/docs/strategy_hub/):
  strategies_hub.json  sha256 5c148d95bfcbd7131e2735939a8098cea74944d2bd8486d94df18b3b6cda8713
  strategies.json      sha256 0b3147fba9f6f7acd3a1eaf5273629e4968db9292d228b208182dc705c99baea
  all_trades.json      sha256 c761b30b540c084ed82c04f6e159aaba770d6b80c3bc2b557a6595d5a17f1820
The hub's generated_at is 2026-12-22T12:39:39Z; freebuff's note says snapshot 19:10 UTC.

Reconstructed freebuff method (from their note):
  * eligible: status not in {ELIMINATED, QUARANTINED, RETIRED, BLOCKED_ON_DATA}, not buyhold
    baseline, n_closed_trades >= 20, not flagged IMPLAUSIBLE
  * rank inside class by leaderboard excess_pct when the class is in
    class_baseline_leaderboard, else by strategies.json excess_ann_pct_per_year
    (fallback ann_pct_per_year)
  * trades: entry_ts >= 2024-01-01 and exit_ts <= 2026-12-22. Freebuff's trade counts
    (e.g. MEMECOIN top-3 = 163) are reproduced only when tier == 'BACKTEST' is required
    (the one HERMES-N05 PAPER_FORWARD trade is excluded) - see verification JSON.
  * capital book: for each date, each open leg contributes (net_pct/100)/holding_days to its
    strategy; strategy daily return = mean over open legs; class = mean over its selected
    strategies (0 when flat); global mix = mean over the 10 classes; compounded daily.
"""
import argparse
import hashlib
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "peer_review", "freebuff_verification.json")
INACTIVE = {"ELIMINATED", "QUARANTINED", "RETIRED", "BLOCKED_ON_DATA"}
WINDOW_START, WINDOW_END = "2024-01-01", "2026-12-22"
EXPECTED_SHA = {
    "strategies_hub.json": "5c148d95bfcbd7131e2735939a8098cea74944d2bd8486d94df18b3b6cda8713",
    "strategies.json": "0b3147fba9f6f7acd3a1eaf5273629e4968db9292d228b208182dc705c99baea",
    "all_trades.json": "c761b30b540c084ed82c04f6e159aaba770d6b80c3bc2b557a6595d5a17f1820",
}
# freebuff's published figures (their report, $1,000 start)
FB_GLOBAL = {"top1": {"final": 1793, "maxDD": -10.6, "cagr": 21.7, "sharpe": 1.32, "trades": 739},
              "top3": {"final": 1470, "maxDD": -8.2, "cagr": 13.8, "sharpe": 1.25, "trades": 1929},
              "blend": {"final": 1624, "maxDD": -9.2, "sharpe": 1.31},
              "top3_per_strategy": {"final": 1456, "maxDD": -6.3, "sharpe": 1.20}}
FB_CLASS_TOP1 = {"BOND": 1003, "COMMODITY": 1645, "CRYPTO": 896, "EQUITY": 1631, "ETF": 1751,
                  "FOREX": 1097, "FUTURES": 2222, "MEMECOIN": 6497, "OPTIONS": 1420, "PENNY": 2888}
FB_CLASS_TOP3 = {"BOND": 954, "COMMODITY": 1628, "CRYPTO": 979, "EQUITY": 1677, "ETF": 1590,
                  "FOREX": 1088, "FUTURES": 2229, "MEMECOIN": 1888, "OPTIONS": 1216, "PENNY": 1917}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub-dir", required=True, help="directory with strategies_hub.json, strategies.json, all_trades.json")
    args = ap.parse_args()
    d = args.hub_dir
    out = {"input": {}, "selection": {}, "global_mixes": {}, "per_class": {}, "checks": {}}
    for f, exp in EXPECTED_SHA.items():
        got = sha256(os.path.join(d, f))
        out["input"][f] = {"sha256": got, "matches_expected": got == exp}

    hub = json.load(open(os.path.join(d, "strategies_hub.json"), encoding="utf-8"))
    sj = json.load(open(os.path.join(d, "strategies.json"), encoding="utf-8"))
    tr = pd.DataFrame(json.load(open(os.path.join(d, "all_trades.json"), encoding="utf-8")))
    out["input"]["hub_generated_at"] = hub.get("generated_at")
    out["input"]["strategies_count"] = len(sj["rows"])
    out["input"]["trades_total"] = len(tr)

    lb = pd.DataFrame(hub["class_baseline_leaderboard"])
    lb["excess_pct"] = pd.to_numeric(lb["excess_pct"], errors="coerce")
    rows = pd.DataFrame(sj["rows"])
    rows = rows[~rows["status"].isin(INACTIVE) & (rows["n_closed_trades"] >= 20)]
    rows = rows[~rows["name"].astype(str).str.lower().str.startswith("buyhold")]
    rows = rows[~rows["id"].isin(lb.loc[lb["flag"] == "IMPLAUSIBLE", "id"])]
    # rank per class: leaderboard excess_pct when class present, else strategies.json excess/ann
    lb_active = lb[~lb["status"].isin(INACTIVE) & (lb["n"] >= 20) & (lb["flag"] != "IMPLAUSIBLE")]
    sel1, sel3, rank_source = {}, {}, {}
    for cls in sorted(rows["asset_class"].unique()):
        if cls in set(lb["class"]):
            g = lb_active[lb_active["class"] == cls].sort_values(["excess_pct", "n"], ascending=[False, False])
            ids = list(g["id"])
            rank_source[cls] = "class_baseline_leaderboard.excess_pct"
        else:
            g = rows[rows["asset_class"] == cls].copy()
            g["rank_val"] = g["excess_ann_pct_per_year"].where(g["excess_ann_pct_per_year"].notna(), g["ann_pct_per_year"])
            g = g.sort_values("rank_val", ascending=False)
            ids = list(g["id"])
            rank_source[cls] = "strategies.json excess_ann_pct_per_year (leaderboard has no class)"
        sel1[cls] = ids[0]
        sel3[cls] = ids[:3]
        out["selection"][cls] = {"top1": ids[0], "top3": ids[:3], "rank_source": rank_source[cls]}
    out["input"]["ranking_source"] = rank_source

    tr["entry_d"] = pd.to_datetime(tr["entry_ts"].str.slice(0, 10))
    tr["exit_d"] = pd.to_datetime(tr["exit_ts"].str.slice(0, 10))
    inwin = tr[(tr["entry_d"] >= WINDOW_START) & (tr["exit_d"] <= WINDOW_END)]
    w = inwin[inwin["tier"] == "BACKTEST"].copy()
    out["input"]["window_rows_all_tiers"] = int(len(inwin))
    out["input"]["window_rows_backtest_tier"] = int(len(w))

    dates = pd.date_range(WINDOW_START, WINDOW_END, freq="D")
    dpos = {x: i for i, x in enumerate(dates)}

    def strat_daily(sid):
        g = w[w["strategy_id"] == sid]
        ret = np.zeros(len(dates))
        cnt = np.zeros(len(dates))
        for e, x, p in zip(g["entry_d"], g["exit_d"], g["net_pct"]):
            days = max((x - e).days, 1)
            st = dpos.get(e)
            if st is None:
                continue
            en = min(st + days, len(dates))
            ret[st:en] += (p / 100.0) / days
            cnt[st:en] += 1
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(cnt > 0, ret / cnt, 0.0), cnt

    def path(r):
        nav = 1000 * np.cumprod(1 + r)
        dd = (nav / np.maximum.accumulate(nav) - 1).min() * 100
        cagr = ((nav[-1] / 1000) ** (365 / (len(dates) - 1)) - 1) * 100
        ms = pd.Series(1 + r, index=dates).groupby([dates.year, dates.month]).prod() - 1
        sh = ms.mean() / ms.std(ddof=1) * np.sqrt(12) if ms.std(ddof=1) > 0 else None
        return {"final_1000": round(float(nav[-1]), 2), "maxDD": round(float(dd), 2), "cagr": round(float(cagr), 2),
                "sharpe_monthly": round(float(sh), 3) if sh is not None else None}

    per = {}
    for cls in sel1:
        r1, c1 = strat_daily(sel1[cls])
        r3 = np.mean([strat_daily(s)[0] for s in sel3[cls]], axis=0)
        n1 = int(len(w[w["strategy_id"] == sel1[cls]]))
        n3 = int(sum(len(w[w["strategy_id"] == s]) for s in sel3[cls]))
        per[cls] = {"top1": {**path(r1), "trades": n1}, "top3": {**path(r3), "trades": n3}}
        out["per_class"][cls] = {"top1": per[cls]["top1"], "top3": per[cls]["top3"],
                                   "matches_freebuff_top1": round(per[cls]["top1"]["final_1000"]) == FB_CLASS_TOP1[cls],
                                   "matches_freebuff_top3": round(per[cls]["top3"]["final_1000"]) == FB_CLASS_TOP3[cls]}
    classes = list(sel1.keys())
    r_top1 = np.mean([strat_daily(sel1[c])[0] for c in classes], axis=0)
    r_top3 = np.mean([np.mean([strat_daily(s)[0] for s in sel3[c]], axis=0) for c in classes], axis=0)
    r_blend = 0.5 * r_top1 + 0.5 * r_top3
    sleeves = [s for c in classes for s in sel3[c]]
    r_top3_ps = np.mean([strat_daily(s)[0] for s in sleeves], axis=0)
    for name, r in [("top1", r_top1), ("top3", r_top3), ("blend", r_blend), ("top3_per_strategy", r_top3_ps)]:
        out["global_mixes"][name] = path(r)
    out["global_mixes"]["top3_per_strategy"]["n_sleeves"] = len(sleeves)
    out["global_mixes"]["top1"]["trades"] = int(sum(len(w[w["strategy_id"] == sel1[c]]) for c in classes))
    out["global_mixes"]["top3"]["trades"] = int(sum(len(w[w["strategy_id"] == s]) for s in sleeves))

    out["checks"]["global_top1_final"] = {"recomputed": out["global_mixes"]["top1"]["final_1000"], "freebuff": FB_GLOBAL["top1"]["final"],
                                             "match_rounded": round(out["global_mixes"]["top1"]["final_1000"]) == FB_GLOBAL["top1"]["final"]}
    out["checks"]["global_top3_final"] = {"recomputed": out["global_mixes"]["top3"]["final_1000"], "freebuff": FB_GLOBAL["top3"]["final"],
                                             "match_rounded": round(out["global_mixes"]["top3"]["final_1000"]) == FB_GLOBAL["top3"]["final"]}
    out["checks"]["global_blend_final"] = {"recomputed": out["global_mixes"]["blend"]["final_1000"], "freebuff": FB_GLOBAL["blend"]["final"],
                                              "match_rounded": round(out["global_mixes"]["blend"]["final_1000"]) == FB_GLOBAL["blend"]["final"]}
    out["checks"]["top3_per_strategy_final"] = {"recomputed": out["global_mixes"]["top3_per_strategy"]["final_1000"], "freebuff": FB_GLOBAL["top3_per_strategy"]["final"],
                                                  "match_rounded": round(out["global_mixes"]["top3_per_strategy"]["final_1000"]) == FB_GLOBAL["top3_per_strategy"]["final"]}
    # effect of NOT restricting to BACKTEST tier (the undocumented filter)
    w_all = inwin.copy()

    def strat_daily_all(sid):
        g = w_all[w_all["strategy_id"] == sid]
        ret = np.zeros(len(dates)); cnt = np.zeros(len(dates))
        for e, x, p in zip(g["entry_d"], g["exit_d"], g["net_pct"]):
            days = max((x - e).days, 1); st = dpos.get(e)
            if st is None:
                continue
            en = min(st + days, len(dates)); ret[st:en] += (p / 100.0) / days; cnt[st:en] += 1
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(cnt > 0, ret / cnt, 0.0), cnt
    r3_all = np.mean([np.mean([strat_daily_all(s)[0] for s in sel3[c]], axis=0) for c in classes], axis=0)
    out["checks"]["top3_without_backtest_tier_filter"] = path(r3_all)
    out["checks"]["memo_top3_without_backtest_tier_filter"] = path(np.mean([strat_daily_all(s)[0] for s in sel3["MEMECOIN"]], axis=0))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1)
    print("wrote", OUT)
    print("input hashes match:", {k: v["matches_expected"] for k, v in out["input"].items() if isinstance(v, dict) and "matches_expected" in v})
    print("global top1:", out["global_mixes"]["top1"], "| freebuff", FB_GLOBAL["top1"])
    print("global top3:", out["global_mixes"]["top3"], "| freebuff", FB_GLOBAL["top3"])
    print("blend:", out["global_mixes"]["blend"], "| freebuff", FB_GLOBAL["blend"])
    print("29 sleeves:", out["global_mixes"]["top3_per_strategy"], "| freebuff", FB_GLOBAL["top3_per_strategy"])
    print("per-class matches top1/top3:", {c: (v["matches_freebuff_top1"], v["matches_freebuff_top3"]) for c, v in out["per_class"].items()})
    print("checks:", json.dumps(out["checks"], indent=1))
    print("trades top1/top3:", out["global_mixes"]["top1"]["trades"], out["global_mixes"]["top3"]["trades"])


if __name__ == "__main__":
    main()
