#!/usr/bin/env python3
"""Count Yahoo Finance daily rows by weekday and year."""
import argparse
import collections
import csv
import json
import os

from common import DATA_DIR, DEFAULT_SYMBOLS, WEEKDAYS, load_series, row_status


def compute_weekdays(symbols):
    comp = {}
    for sym in symbols:
        _, rows = load_series(sym, "1d")
        by_year = collections.defaultdict(collections.Counter)
        for r in rows:
            year = r["date"][:4]
            by_year[year]["{}_{}".format(r["wd"], row_status(r))] += 1
        comp[sym] = {y: dict(sorted(c.items())) for y, c in sorted(by_year.items())}
    return comp


def print_highlights(comp):
    print("=== Weekday priced row checks ===")
    for sym in ("EMAAR.AE", "DFM.AE", "DIB.AE", "EMIRATESNBD.AE"):
        if sym not in comp:
            continue
        fri_2022_2026 = sum(
            comp[sym].get(str(y), {}).get("Fri_priced", 0)
            + comp[sym].get(str(y), {}).get("Fri_zero_volume", 0)
            for y in range(2022, 2027)
        )
        sun_null_2022_2026 = sum(
            comp[sym].get(str(y), {}).get("Sun_null", 0) for y in range(2022, 2027)
        )
        print(
            "{:15s} 2022-2026 Friday priced/zero-vol rows: {:3d} | Sunday null rows: {:3d}".format(
                sym, fri_2022_2026, sun_null_2022_2026
            )
        )

    for sym in ("LUMI.TA", "TEVA.TA", "^TA125.TA"):
        if sym not in comp:
            continue
        sun_pre_2026 = sum(
            c.get("Sun_priced", 0) + c.get("Sun_zero_volume", 0)
            for y, c in comp[sym].items()
            if y < "2026"
        )
        fri_2026 = comp[sym].get("2026", {}).get("Fri_priced", 0)
        print(
            "{:15s} pre-2026 Sunday priced rows: {:3d} | 2026 Friday priced rows: {:3d}".format(
                sym, sun_pre_2026, fri_2026
            )
        )

    for sym in ("2010.SR", "1120.SR"):
        if sym not in comp:
            continue
        sat_all = sum(
            c.get("Sat_priced", 0) + c.get("Sat_zero_volume", 0)
            for c in comp[sym].values()
        )
        print("{:15s} all-year Saturday priced rows: {:3d}".format(sym, sat_all))


def write_outputs(comp, out_dir):
    json_path = os.path.join(out_dir, "weekday_composition_by_year.json")
    csv_path = os.path.join(out_dir, "weekday_counts_by_year.csv")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(comp, f, indent=1)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["symbol", "year"]
            + ["{}_rows".format(d) for d in WEEKDAYS]
            + ["{}_priced".format(d) for d in WEEKDAYS]
        )
        for sym, ys in comp.items():
            for y, c in ys.items():
                total_rows = [
                    sum(v for k, v in c.items() if k.startswith(d + "_")) for d in WEEKDAYS
                ]
                priced = [c.get(d + "_priced", 0) for d in WEEKDAYS]
                w.writerow([sym, y] + total_rows + priced)
    print("Wrote {} and {}".format(csv_path, json_path))


def main():
    parser = argparse.ArgumentParser(description="Count Yahoo daily rows by weekday and year.")
    parser.add_argument("--symbols", nargs="+", default=DEFAULT_SYMBOLS)
    parser.add_argument("--write", action="store_true", help="Write derived CSV/JSON to data/.")
    args = parser.parse_args()

    comp = compute_weekdays(args.symbols)
    print_highlights(comp)
    if args.write:
        write_outputs(comp, DATA_DIR)


if __name__ == "__main__":
    main()
