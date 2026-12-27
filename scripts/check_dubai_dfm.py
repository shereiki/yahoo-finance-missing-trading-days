#!/usr/bin/env python3
"""Compare Yahoo Finance daily history against official Dubai Financial Market (DFM) records.

Because official DFM daily records are exchange data and Yahoo Finance terms limit
redistribution of raw downloads, neither is committed to this repository. Supply your
local official DFM JSON via --official and either point --yahoo-dir at saved Yahoo chart
JSON files or pass --fetch-yahoo to download them into data/raw/dfm_yahoo/.
"""
import argparse
import collections
import csv
import datetime
import json
import math
import os
import statistics

from common import DATA_DIR, RAW_DIR
from fetch_yahoo import fetch_chart, utc_timestamp

LARGE_NAMES = [
    "EMAAR",
    "EMIRATESNBD",
    "AIRARABIA",
    "TALABAT",
    "PARKIN",
    "DFM",
    "DIB",
    "DU",
    "DEWA",
    "TECOM",
]


def load_official_dfm(path, start_date="2025-01-01", end_date="2026-12-10"):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    official = collections.defaultdict(dict)
    for ds, rows in raw.items():
        if ds < start_date or ds > end_date:
            continue
        for row in rows:
            if len(row) >= 8 and row[2] and row[6]:
                official[row[0]][ds] = (float(row[2]), int(row[6]), float(row[7] or 0.0))
    return official


def find_yahoo_file(symbol, yahoo_dirs):
    candidates = [
        "{}.1d.json".format(symbol),
        "{}.AE_1d.json".format(symbol),
        "{}.AE.json".format(symbol),
        "{}.json".format(symbol),
    ]
    for d in yahoo_dirs:
        if not d or not os.path.isdir(d):
            continue
        for name in candidates:
            p = os.path.join(d, name)
            if os.path.exists(p) and os.path.getsize(p) > 20:
                return p
    return None


def load_yahoo_daily_map(path):
    try:
        with open(path, encoding="utf-8") as f:
            r = json.load(f)["chart"]["result"][0]
    except Exception:
        return None
    off = r["meta"].get("gmtoffset", 0)
    q = r["indicators"]["quote"][0]
    out = {}
    for i, ts in enumerate(r.get("timestamp") or []):
        ds = datetime.datetime.fromtimestamp(ts + off, datetime.timezone.utc).date().isoformat()
        out[ds] = (q["close"][i], q["volume"][i])
    return out


def log_returns(series):
    out = []
    for (_, c0), (d1, c1) in zip(series, series[1:]):
        if c0 and c1 and c0 > 0 and c1 > 0:
            out.append((d1, math.log(c1 / c0)))
    return out


def monday_mean_abs_pct(rets):
    vals = [abs(r) for d, r in rets if datetime.date.fromisoformat(d).strftime("%a") == "Mon"]
    return statistics.mean(vals) * 100.0 if vals else float("nan")


def main():
    parser = argparse.ArgumentParser(description="Verify Dubai Yahoo daily data vs official DFM records.")
    parser.add_argument("--official", required=True, help="Path to local official DFM daily JSON.")
    parser.add_argument(
        "--yahoo-dir",
        action="append",
        default=[],
        help="Directory containing Yahoo chart JSON files (may be given multiple times).",
    )
    parser.add_argument(
        "--fetch-yahoo",
        action="store_true",
        help="Download missing DFM symbols from Yahoo Finance into data/raw/dfm_yahoo/.",
    )
    parser.add_argument("--start", default="2025-01-01")
    parser.add_argument("--end", default="2026-12-10")
    parser.add_argument("--min-sessions", type=int, default=200)
    parser.add_argument("--write", action="store_true", help="Write derived CSV/JSON summaries to data/.")
    args = parser.parse_args()

    official = load_official_dfm(args.official, start_date=args.start, end_date=args.end)
    dfm_raw_dir = os.path.join(RAW_DIR, "dfm_yahoo")
    search_dirs = list(args.yahoo_dir) + [dfm_raw_dir]

    eligible = sorted(s for s, days in official.items() if len(days) >= args.min_sessions)

    if args.fetch_yahoo:
        os.makedirs(dfm_raw_dir, exist_ok=True)
        p1 = utc_timestamp(2024, 12, 1)
        p2 = utc_timestamp(2026, 12, 28)
        for s in eligible:
            if find_yahoo_file(s, search_dirs) is None:
                out_p = os.path.join(dfm_raw_dir, "{}.1d.json".format(s))
                try:
                    fetch_chart(s + ".AE", "1d", p1, p2, out_p, sleep_sec=0.8)
                except Exception as exc:
                    print("skip {}: {}".format(s, exc))

    yahoo_map = {}
    for s in eligible:
        p = find_yahoo_file(s, search_dirs)
        if p:
            data = load_yahoo_daily_map(p)
            if data:
                yahoo_map[s] = data

    liquid = sorted(s for s in eligible if s in yahoo_map)
    print(
        "Official symbols: {} | Eligible (>={} sessions): {} | Matched on Yahoo: {}".format(
            len(official), args.min_sessions, len(eligible), len(liquid)
        )
    )

    tot = fri = fri_miss = 0
    fri_vol = tot_vol = 0
    fri_aed = tot_aed = 0.0
    for s in liquid:
        for d, (c, v, a) in official[s].items():
            tot += 1
            tot_vol += v
            tot_aed += a
            if datetime.date.fromisoformat(d).strftime("%a") == "Fri":
                fri += 1
                fri_vol += v
                fri_aed += a
                y = yahoo_map[s].get(d)
                if y is None or y[0] is None:
                    fri_miss += 1

    print(
        "Sessions: {} | Fridays: {} ({:.2f}%) | Missing on Yahoo: {} of {}".format(
            tot, fri, 100.0 * fri / tot, fri_miss, fri
        )
    )
    print(
        "Friday value traded: {:.2f}bn AED of {:.2f}bn AED ({:.2f}%)".format(
            fri_aed / 1e9, tot_aed / 1e9, 100.0 * fri_aed / tot_aed
        )
    )

    sun = collections.Counter()
    for s in liquid:
        for d, (c, v) in yahoo_map[s].items():
            if args.start <= d <= args.end and datetime.date.fromisoformat(d).strftime("%a") == "Sun":
                sun["null" if c is None else ("zero_vol" if not v else "has_data")] += 1
    print("Yahoo Sunday rows ({} to {}): {}".format(args.start, args.end, dict(sun)))

    rows_out = []
    for s in liquid:
        od = sorted(official[s].keys())
        oser = [(d, official[s][d][0]) for d in od]
        oret = log_returns(oser)

        yd = sorted(
            d for d in yahoo_map[s] if od[0] <= d <= args.end and yahoo_map[s][d][0] is not None
        )
        yser = [(d, yahoo_map[s][d][0]) for d in yd]
        yret = log_returns(yser)

        yser_clean = [(d, yahoo_map[s][d][0]) for d in yd if d in official[s]]
        yret_clean = log_returns(yser_clean)

        ov = statistics.stdev(r for _, r in oret) * math.sqrt(252) * 100.0
        yv = statistics.stdev(r for _, r in yret) * math.sqrt(252) * 100.0
        yv_clean = statistics.stdev(r for _, r in yret_clean) * math.sqrt(252) * 100.0
        err = (yv / ov - 1.0) * 100.0
        err_clean = (yv_clean / ov - 1.0) * 100.0
        rows_out.append(
            {
                "symbol": s,
                "official_sessions": len(oret),
                "yahoo_daily_rows_used": len(yret),
                "official_annualized_vol_pct": round(ov, 2),
                "yahoo_annualized_vol_pct": round(yv, 2),
                "yahoo_vol_error_pct": round(err, 2),
                "yahoo_cleaned_vol_error_pct": round(err_clean, 2),
                "official_monday_mean_abs_return_pct": round(monday_mean_abs_pct(oret), 3),
                "yahoo_monday_mean_abs_return_pct": round(monday_mean_abs_pct(yret), 3),
                "yahoo_cleaned_monday_mean_abs_return_pct": round(
                    monday_mean_abs_pct(yret_clean), 3
                ),
            }
        )

    errs = [r["yahoo_vol_error_pct"] for r in rows_out]
    errs_clean = [r["yahoo_cleaned_vol_error_pct"] for r in rows_out]
    mo = statistics.mean(r["official_monday_mean_abs_return_pct"] for r in rows_out)
    my = statistics.mean(r["yahoo_monday_mean_abs_return_pct"] for r in rows_out)
    print(
        "Volatility error across {} stocks (as downloaded): median {:+.2f}%, mean {:+.2f}%, {:.1f}% higher".format(
            len(rows_out),
            statistics.median(errs),
            statistics.mean(errs),
            100.0 * sum(e > 0 for e in errs) / len(errs),
        )
    )
    print(
        "Monday mean |return|: official {:.3f}% vs Yahoo {:.3f}% ({:+.1f}%)".format(
            mo, my, (my / mo - 1.0) * 100.0
        )
    )

    print("\nTen large Dubai names:")
    by_sym = {r["symbol"]: r for r in rows_out}
    for name in LARGE_NAMES:
        if name in by_sym:
            r = by_sym[name]
            print(
                "  {:12s} official {:5.2f}% | Yahoo {:5.2f}% | diff {:+5.1f}%".format(
                    name,
                    r["official_annualized_vol_pct"],
                    r["yahoo_annualized_vol_pct"],
                    r["yahoo_vol_error_pct"],
                )
            )

    if args.write:
        csv_path = os.path.join(DATA_DIR, "dubai_volatility_by_stock.csv")
        cols = [
            "symbol",
            "official_sessions",
            "yahoo_daily_rows_used",
            "official_annualized_vol_pct",
            "yahoo_annualized_vol_pct",
            "yahoo_vol_error_pct",
            "yahoo_cleaned_vol_error_pct",
            "official_monday_mean_abs_return_pct",
            "yahoo_monday_mean_abs_return_pct",
        ]
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows_out:
                w.writerow(r)
        print("Wrote", csv_path)


if __name__ == "__main__":
    main()
