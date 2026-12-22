#!/usr/bin/env python3
"""Fetch daily OHLC for the benchmark / research-backed-rule panel.

Writes benchmarks_daily.csv.gz next to this script (gzip CSV, ~2.1 MB).
Run:  python fetch_benchmarks.py
Requires: yfinance + pandas (host Python at
C:/Users/zerou/AppData/Local/Programs/Python/Python314/python.exe has both).

Universe: 12 liquid US-listed ETFs that all existed before 2010 (so the
universe is point-in-time from 2010 with no later additions), plus BTC-USD and
ETH-USD (shorter histories; only used when they have 252 trading days of their
own history).
Data is Yahoo Finance via yfinance, auto_adjust=True (split/dividend
adjusted OHLC).

The CSV columns are: symbol,date,open,high,low,close,volume
"""
import os
import sys

import pandas as pd

TICKERS = ["SPY", "QQQ", "TLT", "IEF", "GLD", "DBC", "EFA", "EEM", "XLE", "XLV", "XLF", "XLK",
            "BTC-USD", "ETH-USD"]
START = "2009-12-01"
END = "2026-12-23"


def main():
    import yfinance as yf
    here = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(here, "benchmarks_daily.csv.gz")
    frames = []
    for t in TICKERS:
        df = yf.download(t, start=START, end=END, progress=False, auto_adjust=True,
                         group_by="ticker", threads=False)
        if df is None or df.empty:
            print(t, "EMPTY", file=sys.stderr)
            continue
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(-1)
        df = df.reset_index()
        df["symbol"] = t
        frames.append(df[["symbol", "Date", "Open", "High", "Low", "Close", "Volume"]])
    out = pd.concat(frames, ignore_index=True)
    out.columns = ["symbol", "date", "open", "high", "low", "close", "volume"]
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    out = out.sort_values(["symbol", "date"])
    out.to_csv(out_path, index=False, compression="gzip")
    print("wrote", out_path, len(out), "rows,", os.path.getsize(out_path), "bytes")
    print(out.groupby("symbol").agg(n=("date", "size"), first=("date", "min"), last=("date", "max")).to_string())


if __name__ == "__main__":
    main()
