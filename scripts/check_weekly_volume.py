#!/usr/bin/env python3
"""Compare Yahoo Finance yearly weekly volume with the sum of daily volumes."""
import argparse
import collections
import csv
import json
import os

from common import DATA_DIR, DEFAULT_SYMBOLS, load_series


def compute_volume_gaps(symbols, min_year="2005"):
    result = {}
    for sym in symbols:
        _, daily = load_series(sym, "1d")
        _, weekly = load_series(sym, "1wk")
        dv = collections.defaultdict(int)
        wv = collections.defaultdict(int)
        for r in daily:
            if r["v"]:
                dv[r["date"][:4]] += int(r["v"])
        for r in weekly:
            if r["v"]:
                wv[r["date"][:4]] += int(r["v"])
        years = sorted(set(dv) | set(wv))
        result[sym] = {
            y: {
                "daily_sum": dv[y],
                "weekly_sum": wv[y],
                "weekly_excess_pct": round((wv[y] / dv[y] - 1.0) * 100.0, 2)
                if dv[y]
                else None,
            }
            for y in years
            if y >= min_year
        }
    return result


def print_summary(vol):
    print("=== Weekly vs daily volume excess (%) ===")
    checks = [
        ("EMAAR.AE", [str(y) for y in range(2019, 2027)]),
        ("LUMI.TA", [str(y) for y in range(2019, 2027)]),
        ("2010.SR", [str(y) for y in range(2010, 2017)]),
        ("1120.SR", [str(y) for y in range(2010, 2017)]),
    ]
    for sym, years in checks:
        if sym not in vol:
            continue
        parts = []
        for y in years:
            entry = vol[sym].get(y)
            if entry and entry["weekly_excess_pct"] is not None:
                parts.append("{}: {:+.2f}%".format(y, entry["weekly_excess_pct"]))
        print("{:12s} {}".format(sym, " | ".join(parts)))


def write_outputs(vol, out_dir):
    json_path = os.path.join(out_dir, "daily_vs_weekly_volume_by_year.json")
    csv_path = os.path.join(out_dir, "daily_vs_weekly_volume_by_year.csv")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(vol, f, indent=1)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "year", "daily_volume_sum", "weekly_volume_sum", "weekly_excess_pct"])
        for sym, ys in vol.items():
            for y, v in ys.items():
                w.writerow([sym, y, v["daily_sum"], v["weekly_sum"], v["weekly_excess_pct"]])
    print("Wrote {} and {}".format(csv_path, json_path))


def main():
    parser = argparse.ArgumentParser(description="Compare weekly vs daily Yahoo Finance volumes.")
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS)
    parser.add_argument("--write", action="store_true", help="Write derived CSV/JSON to data/.")
    args = parser.parse_args()

    vol = compute_volume_gaps(args.symbols)
    print_summary(vol)
    if args.write:
        write_outputs(vol, DATA_DIR)


if __name__ == "__main__":
    main()
