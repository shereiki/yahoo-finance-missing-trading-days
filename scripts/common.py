"""Shared helpers for loading Yahoo Finance chart JSON files."""
import datetime
import json
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(REPO_ROOT, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")

DEFAULT_SYMBOLS = [
    "EMAAR.AE",
    "DFM.AE",
    "DIB.AE",
    "EMIRATESNBD.AE",
    "LUMI.TA",
    "TEVA.TA",
    "^TA125.TA",
    "2010.SR",
    "1120.SR",
    "NBK.KW",
]

WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def raw_filename(symbol, interval, suffix=""):
    safe = symbol.replace("^", "IDX_")
    if suffix:
        return os.path.join(RAW_DIR, "{}_{}_{}.json".format(safe, interval, suffix))
    return os.path.join(RAW_DIR, "{}_{}.json".format(safe, interval))


def parse_chart_json(payload):
    result = payload["chart"]["result"][0]
    meta = result["meta"]
    offset = meta.get("gmtoffset", 0)
    quote = result["indicators"]["quote"][0]
    timestamps = result.get("timestamp") or []
    rows = []
    for i, ts in enumerate(timestamps):
        dt = datetime.datetime.fromtimestamp(ts + offset, tz=datetime.timezone.utc)
        rows.append(
            {
                "date": dt.date().isoformat(),
                "wd": dt.strftime("%a"),
                "timestamp": ts,
                "local_iso": dt.isoformat(),
                "o": quote["open"][i],
                "h": quote["high"][i],
                "l": quote["low"][i],
                "c": quote["close"][i],
                "v": quote["volume"][i],
            }
        )
    return meta, rows


def load_series(symbol, interval, suffix="", raw_dir=None):
    base = raw_dir or RAW_DIR
    safe = symbol.replace("^", "IDX_")
    if suffix:
        path = os.path.join(base, "{}_{}_{}.json".format(safe, interval, suffix))
    else:
        path = os.path.join(base, "{}_{}.json".format(safe, interval))
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    return parse_chart_json(payload)


def row_status(row):
    if row["c"] is None:
        return "null"
    if not row["v"]:
        return "zero_volume"
    return "priced"
