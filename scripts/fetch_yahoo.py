#!/usr/bin/env python3
"""Download Yahoo Finance daily (1d) and weekly (1wk) chart JSON into data/raw/."""
import argparse
import datetime
import os
import time
import urllib.parse
import urllib.request

from common import DEFAULT_SYMBOLS, RAW_DIR, raw_filename


def utc_timestamp(year, month, day):
    return int(datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc).timestamp())


def fetch_chart(symbol, interval, period1, period2, out_path, force=False, sleep_sec=1.2):
    if os.path.exists(out_path) and not force:
        print("skip (cached): {} {} -> {}".format(symbol, interval, os.path.basename(out_path)))
        return
    url = (
        "https://query2.finance.yahoo.com/v8/finance/chart/{}"
        "?period1={}&period2={}&interval={}&events=div%2Csplit"
    ).format(urllib.parse.quote(symbol), period1, period2, interval)
    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
                },
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as f:
                f.write(data)
            print("ok: {} {} ({:,} bytes)".format(symbol, interval, len(data)))
            time.sleep(sleep_sec)
            return
        except Exception as exc:
            last_err = exc
            print("retry {}/3: {} {} ({})".format(attempt, symbol, interval, exc))
            time.sleep(3.0 * attempt)
    raise RuntimeError("Failed to download {} {}: {}".format(symbol, interval, last_err))


def main():
    parser = argparse.ArgumentParser(description="Fetch Yahoo Finance 1d and 1wk chart data.")
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=DEFAULT_SYMBOLS,
        help="Yahoo ticker symbols to download.",
    )
    parser.add_argument("--start", default="2000-01-01", help="Start date YYYY-MM-DD (UTC).")
    parser.add_argument("--end", default="2026-12-28", help="End date YYYY-MM-DD (UTC).")
    parser.add_argument("--force", action="store_true", help="Re-download existing files.")
    args = parser.parse_args()

    y1, m1, d1 = [int(x) for x in args.start.split("-")]
    y2, m2, d2 = [int(x) for x in args.end.split("-")]
    p1 = utc_timestamp(y1, m1, d1)
    p2 = utc_timestamp(y2, m2, d2)

    os.makedirs(RAW_DIR, exist_ok=True)
    for sym in args.symbols:
        for interval in ("1d", "1wk"):
            out_path = raw_filename(sym, interval)
            fetch_chart(sym, interval, p1, p2, out_path, force=args.force)

    # Short 1wk window around October 2023 for TA-125 to verify exact weekly bar alignment
    oct_out = raw_filename("^TA125.TA", "1wk", suffix="oct2023")
    fetch_chart(
        "^TA125.TA",
        "1wk",
        utc_timestamp(2023, 9, 20),
        utc_timestamp(2023, 10, 25),
        oct_out,
        force=args.force,
    )


if __name__ == "__main__":
    main()
