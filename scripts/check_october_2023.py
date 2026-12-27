#!/usr/bin/env python3
"""Verify the missing Sunday, October 8, 2023 TA-125 session against Yahoo's weekly bar."""
import argparse
import json
import os

from common import DATA_DIR, load_series


def main():
    parser = argparse.ArgumentParser(description="Check TA-125 October 2023 daily vs weekly bars.")
    parser.add_argument("--write", action="store_true", help="Write october_2023_ta125.json to data/.")
    args = parser.parse_args()

    _, daily = load_series("^TA125.TA", "1d")
    oct_daily = [
        {k: r[k] for k in ("date", "wd", "o", "h", "l", "c", "v")}
        for r in daily
        if "2023-10-01" <= r["date"] <= "2023-10-13"
    ]

    _, weekly = load_series("^TA125.TA", "1wk", suffix="oct2023")
    oct_weekly = [
        {
            "bar_start_local": r["local_iso"],
            "o": r["o"],
            "h": r["h"],
            "l": r["l"],
            "c": r["c"],
            "v": r["v"],
        }
        for r in weekly
    ]

    sum_mon_thu = sum(
        int(r["v"])
        for r in oct_daily
        if "2023-10-02" <= r["date"] <= "2023-10-05" and r["v"]
    )
    has_oct8 = any(r["date"] == "2023-10-08" for r in oct_daily)

    wk_oct = None
    for b in oct_weekly:
        if b["bar_start_local"].startswith("2023-10-01") or b["bar_start_local"].startswith("2023-10-02"):
            wk_oct = b
            break

    print("=== October 2023 TA-125 check ===")
    for r in oct_daily:
        c_str = "{:.2f}".format(r["c"]) if r["c"] is not None else "null"
        v_str = "{:,}".format(int(r["v"])) if r["v"] is not None else "null"
        print("  {} ({}) close={} vol={}".format(r["date"], r["wd"], c_str, v_str))

    print("Has 2023-10-08 (Sun) row in daily series:", has_oct8)
    print("Daily volume sum Mon Oct 2 to Thu Oct 5: {:,}".format(sum_mon_thu))
    if wk_oct:
        wk_vol = int(wk_oct["v"] or 0)
        print(
            "Weekly bar (start {}): close={:.2f}, volume={:,}".format(
                wk_oct["bar_start_local"], wk_oct["c"], wk_vol
            )
        )
        print("Weekly minus daily (missing Sunday volume): {:,}".format(wk_vol - sum_mon_thu))

    if args.write:
        out_path = os.path.join(DATA_DIR, "october_2023_ta125.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "daily_1d": oct_daily,
                    "weekly_1wk_short_window": oct_weekly,
                    "daily_volume_mon_oct2_to_thu_oct5": sum_mon_thu,
                },
                f,
                indent=1,
            )
        print("Wrote", out_path)


if __name__ == "__main__":
    main()
