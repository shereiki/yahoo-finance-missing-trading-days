#!/usr/bin/env python3
"""Publication-grade editorial SVG chart generator (FT / Economist style, stdlib only).

Reads verified derived summary files from data/ (or base-redesign/github/.../data/)
and writes desktop and mobile SVGs for Figures 1 through 4 plus the Dubai volatility
dumbbell comparison visual.
"""
import collections
import csv
import datetime
import json
import os
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_CANDIDATES = [
    os.path.abspath(os.path.join(HERE, "..", "data")),
    os.path.abspath(os.path.join(HERE, "..", "github", "yahoo-finance-missing-trading-days", "data")),
    os.path.abspath(os.path.join(HERE, "..", "..", "base-redesign", "github", "yahoo-finance-missing-trading-days", "data")),
]

# Unified editorial semantic palette (FT / Economist discipline)
INK = "#11131A"
BODY = "#262B38"
MUTED = "#525866"
FAINT = "#6E7483"
GRID = "#E3E0D8"
RULE = "#CFCBC1"
BASELINE = "#484E5C"

NAVY = "#1C2C54"          # Official / exchange (new) / present in Yahoo
NAVY_MID = "#4F6B94"      # Exchange (prior week) / partial year
NAVY_WHISKER = "#8EA3C0"  # Intraday H-L whisker
SLATE = "#7C8EA6"         # Aligned years / Kuwait comparison baseline
ALIGNED_BG = "#E4E8F0"    # Yahoo aligned track fill
ALIGNED_STROKE = "#BCC6D6"
CLOSED_CELL = "#F0EEE8"   # Exchange closed / weekend cell
ROW_ALT = "#FAF9F6"       # Subtle alternating table/dumbbell tint

CRIMSON = "#B8292F"       # Missing trading day / mismatch / Yahoo inflation
CRIMSON_TRANS = "#DF7B76" # Mid-year transition (Saudi 2013)
CRIMSON_TINT = "#FDF1F0"  # Subtle mismatch span / missing slot blush
CRIMSON_LINE = "#D98E8B"  # Dashed missing slot border

SANS = "'Inter Tight', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"

TOP10_ORDER = [
    "AIRARABIA", "TALABAT", "EMAAR", "PARKIN", "DFM",
    "EMIRATESNBD", "DU", "DIB", "DEWA", "TECOM",
]


def find_data_dir():
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        return os.path.abspath(sys.argv[1])
    for cand in DEFAULT_DATA_CANDIDATES:
        if os.path.exists(os.path.join(cand, "weekday_counts_by_year.csv")):
            return cand
    raise FileNotFoundError("Could not locate derived CSV/JSON data directory")


def svg_wrap(w, h, body, title=""):
    t_el = "  <title>{}</title>\n".format(escape(title)) if title else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        'width="{w}" height="{h}" role="img">\n'
        '{t_el}'
        '  <style>\n'
        '    text {{ font-family: {sans}; font-variant-numeric: tabular-nums; }}\n'
        '  </style>\n'
        '{body}\n'
        '</svg>\n'
    ).format(w=w, h=h, t_el=t_el, sans=SANS, body="\n".join(body))


def txt(x, y, s, size=11.5, fill=INK, weight="400", anchor="start", style="", ls=""):
    extra = ""
    if style:
        extra += ' font-style="{}"'.format(style)
    if ls:
        extra += ' letter-spacing="{}"'.format(ls)
    return (
        '  <text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
        'fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>'
    ).format(x=x, y=y, size=size, weight=weight, fill=fill, anchor=anchor, extra=extra, s=escape(str(s)))


# =====================================================================
# FIGURE 1: Trading-Week Calendar Alignment (Desktop + Mobile SVGs)
# =====================================================================
def build_fig1_desktop():
    W, H = 760, 312
    x0, x1 = 162.0, 614.0
    col_r = 632.0
    start = datetime.date(2005, 1, 1)
    end = datetime.date(2026, 12, 31)
    span_days = float((end - start).days)

    def sx(d):
        return x0 + ((d - start).days / span_days) * (x1 - x0)

    el = []

    # Clean top inline key aligned with timeline
    ky = 16.0
    items = [
        (0, NAVY_MID, None, "Exchange (prior week)", MUTED, "500"),
        (142, NAVY, None, "Exchange (new week)", MUTED, "500"),
        (280, ALIGNED_BG, ALIGNED_STROKE, "Yahoo matches", MUTED, "500"),
        (394, CRIMSON, None, "Yahoo drops 1 day/week", CRIMSON, "600"),
    ]
    for ix, fill_c, stroke_c, label, tfill, tw in items:
        st = ' stroke="{}" stroke-width="0.9"'.format(stroke_c) if stroke_c else ""
        el.append('  <rect x="{x}" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"{st}/>'.format(
            x=ix, y=ky - 8, c=fill_c, st=st
        ))
        el.append(txt(ix + 16, ky, label, size=11.0, fill=tfill, weight=tw))

    # Right summary column header
    el.append(txt(col_r, ky, "Yahoo fixed filter", size=11.0, fill=INK, weight="700"))
    el.append('  <line x1="{x0}" y1="27" x2="{x1}" y2="27" stroke="{c}" stroke-width="0.8"/>'.format(
        x0=0, x1=W, c=GRID
    ))

    # Vertical hairline year guides behind tracks
    tick_years = [2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026]
    for yr in tick_years:
        gx = sx(datetime.date(yr, 1, 1))
        el.append('  <line x1="{x:.1f}" y1="36" x2="{x:.1f}" y2="278" stroke="{c}" stroke-width="0.8"/>'.format(
            x=gx, c=GRID
        ))
        el.append(txt(gx, 297, str(yr), size=11.0, fill=MUTED, anchor="middle"))

    markets = [
        {
            "name": "Israel (TASE)",
            "sub": "Switched Jan 5, 2026",
            "sw": datetime.date(2026, 1, 5),
            "sw_lbl": "Jan 2026",
            "ex_left": "Sun to Thu",
            "ex_right": "Mon to Fri",
            "y_left": "Missing Sundays",
            "y_right": "",
            "miss": "left",
            "filter": "Mon to Fri",
            "status": "Aligned since Jan 2026",
            "status_col": MUTED,
            "status_w": "500",
        },
        {
            "name": "Dubai (DFM)",
            "sub": "Switched Jan 3, 2022",
            "sw": datetime.date(2022, 1, 3),
            "sw_lbl": "Jan 2022",
            "ex_left": "Sun to Thu",
            "ex_right": "Mon to Fri",
            "y_left": "Matches exchange",
            "y_right": "Missing Fridays",
            "miss": "right",
            "filter": "Sun to Thu",
            "status": "Missing Fridays now",
            "status_col": CRIMSON,
            "status_w": "700",
        },
        {
            "name": "Saudi Arabia",
            "sub": "Switched Jun 29, 2013",
            "sw": datetime.date(2013, 6, 29),
            "sw_lbl": "Jun 2013",
            "ex_left": "Sat to Wed",
            "ex_right": "Sun to Thu",
            "y_left": "Missing Saturdays",
            "y_right": "Matches exchange",
            "miss": "left",
            "filter": "Sun to Thu",
            "status": "Aligned since Jun 2013",
            "status_col": MUTED,
            "status_w": "500",
        },
    ]

    row_ys = [58.0, 138.0, 218.0]
    ex_h = 21.0
    yah_h = 22.0
    gap = 4.0

    for idx, (m, ry) in enumerate(zip(markets, row_ys)):
        if idx > 0:
            el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.7"/>'.format(
                y=ry - 24, w=W, c=GRID
            ))

        swx = sx(m["sw"])
        yy = ry + ex_h + gap

        # Left market name + switch date
        el.append(txt(0, ry + 15, m["name"], size=13.0, fill=INK, weight="700"))
        el.append(txt(0, ry + 32, m["sub"], size=10.8, fill=MUTED, weight="400"))

        # Track labels flush right next to bars
        el.append(txt(x0 - 8, ry + 14.5, "Exchange", size=10.8, fill=MUTED, weight="500", anchor="end"))
        el.append(txt(x0 - 8, yy + 15.0, "Yahoo", size=10.8, fill=INK, weight="600", anchor="end"))

        # Exchange bar
        w_l = swx - x0
        w_r = x1 - swx
        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=x0, y=ry, w=w_l, h=ex_h, c=NAVY_MID
        ))
        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=swx, y=ry, w=w_r, h=ex_h, c=NAVY
        ))
        if w_l >= 74:
            el.append(txt(x0 + w_l / 2.0, ry + 14.5, m["ex_left"], size=11.0, fill="#FFFFFF", weight="600", anchor="middle"))
        if w_r >= 74:
            el.append(txt(swx + w_r / 2.0, ry + 14.5, m["ex_right"], size=11.0, fill="#FFFFFF", weight="600", anchor="middle"))

        # Yahoo daily bar
        if m["miss"] == "left":
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=x0, y=yy, w=w_l, h=yah_h, c=CRIMSON
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}" stroke="{s}" stroke-width="0.8"/>'.format(
                x=swx, y=yy, w=w_r, h=yah_h, c=ALIGNED_BG, s=ALIGNED_STROKE
            ))
            if w_l >= 96:
                el.append(txt(x0 + w_l / 2.0, yy + 15.0, m["y_left"], size=11.2, fill="#FFFFFF", weight="700", anchor="middle"))
            if w_r >= 96 and m["y_right"]:
                el.append(txt(swx + w_r / 2.0, yy + 15.0, m["y_right"], size=11.0, fill=BODY, weight="500", anchor="middle"))
        else:
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}" stroke="{s}" stroke-width="0.8"/>'.format(
                x=x0, y=yy, w=w_l, h=yah_h, c=ALIGNED_BG, s=ALIGNED_STROKE
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=swx, y=yy, w=w_r, h=yah_h, c=CRIMSON
            ))
            if w_l >= 96:
                el.append(txt(x0 + w_l / 2.0, yy + 15.0, m["y_left"], size=11.0, fill=BODY, weight="500", anchor="middle"))
            if w_r >= 90:
                el.append(txt(swx + w_r / 2.0, yy + 15.0, m["y_right"], size=11.0, fill="#FFFFFF", weight="700", anchor="middle"))

        # Crisp consistent switch rule across both bars with date label above
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.6"/>'.format(
            x=swx, y1=ry - 5, y2=yy + yah_h + 4, c=INK
        ))
        el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{c}"/>'.format(x=swx, y=ry - 5, c=INK))
        sw_anchor = "end" if m["sw"].year >= 2025 else "middle"
        sw_tx = swx + 16 if sw_anchor == "end" else swx
        el.append(txt(sw_tx, ry - 11, m["sw_lbl"], size=10.8, fill=INK, weight="700", anchor=sw_anchor))

        # Right summary column (aligned across all 3 markets)
        el.append(txt(col_r, ry + 15, m["filter"], size=12.2, fill=INK, weight="700"))
        el.append(txt(col_r, ry + 32, m["status"], size=10.8, fill=m["status_col"], weight=m["status_w"]))

    # Bottom hairline baseline
    el.append('  <line x1="{x0:.1f}" y1="278" x2="{x1:.1f}" y2="278" stroke="{c}" stroke-width="1.1"/>'.format(
        x0=x0, x1=x1, c=BASELINE
    ))
    return svg_wrap(W, H, el, "Trading week calendar alignment, 2005 to 2026")


def build_fig1_mobile():
    W, H = 340, 466
    x0, x1 = 62.0, 336.0
    start = datetime.date(2005, 1, 1)
    end = datetime.date(2026, 12, 31)
    span_days = float((end - start).days)

    def sx(d):
        return x0 + ((d - start).days / span_days) * (x1 - x0)

    el = []

    # 2-row crisp key
    ky1, ky2 = 14.0, 34.0
    el.append('  <rect x="0" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=NAVY_MID))
    el.append(txt(16, ky1, "Exchange (prior)", size=11.5, fill=MUTED, weight="500"))
    el.append('  <rect x="132" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=NAVY))
    el.append(txt(148, ky1, "Exchange (new)", size=11.5, fill=MUTED, weight="500"))

    el.append('  <rect x="0" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}" stroke="{s}" stroke-width="0.9"/>'.format(
        y=ky2 - 8, c=ALIGNED_BG, s=ALIGNED_STROKE
    ))
    el.append(txt(16, ky2, "Yahoo matches", size=11.5, fill=MUTED, weight="500"))
    el.append('  <rect x="132" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky2 - 8, c=CRIMSON))
    el.append(txt(148, ky2, "Yahoo drops 1 day/wk", size=11.5, fill=CRIMSON, weight="600"))

    el.append('  <line x1="0" y1="45" x2="{w}" y2="45" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

    markets = [
        {
            "name": "Israel (TASE)",
            "sw_txt": "Switched Jan 2026",
            "desc": "Exchange: Sun-Thu to Mon-Fri | Yahoo: Mon-Fri",
            "sw": datetime.date(2026, 1, 5),
            "ex_l": "Sun to Thu",
            "ex_r": "",
            "y_l": "Missing Sundays",
            "y_r": "",
            "miss": "left",
        },
        {
            "name": "Dubai (DFM)",
            "sw_txt": "Switched Jan 2022",
            "desc": "Exchange: Sun-Thu to Mon-Fri | Yahoo: Sun-Thu",
            "sw": datetime.date(2022, 1, 3),
            "ex_l": "Sun to Thu",
            "ex_r": "Mon-Fri",
            "y_l": "Matches exchange",
            "y_r": "No Fri",
            "miss": "right",
        },
        {
            "name": "Saudi Arabia (Tadawul)",
            "sw_txt": "Switched Jun 2013",
            "desc": "Exchange: Sat-Wed to Sun-Thu | Yahoo: Sun-Thu",
            "sw": datetime.date(2013, 6, 29),
            "ex_l": "Sat-Wed",
            "ex_r": "Sun to Thu",
            "y_l": "Missing Sat",
            "y_r": "Matches exchange",
            "miss": "left",
        },
    ]

    block_ys = [68.0, 200.0, 332.0]
    ex_h = 20.0
    yah_h = 22.0
    gap = 4.0
    tick_years = [2005, 2010, 2015, 2020, 2026]

    for idx, (m, by) in enumerate(zip(markets, block_ys)):
        if idx > 0:
            el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                y=by - 18, w=W, c=GRID
            ))
        el.append(txt(0, by, m["name"], size=13.5, fill=INK, weight="700"))
        el.append(txt(W, by, m["sw_txt"], size=11.5, fill=MUTED, weight="600", anchor="end"))
        el.append(txt(0, by + 17, m["desc"], size=11.5, fill=MUTED, weight="500"))

        ry = by + 28.0
        yy = ry + ex_h + gap
        swx = sx(m["sw"])
        w_l = swx - x0
        w_r = x1 - swx

        # Subtle vertical gridlines in track area
        for yr in tick_years:
            gx = sx(datetime.date(yr, 1, 1))
            el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="0.7"/>'.format(
                x=gx, y1=ry - 2, y2=yy + yah_h + 2, c=GRID
            ))

        el.append(txt(x0 - 6, ry + 14.0, "Exchange", size=11.5, fill=MUTED, weight="500", anchor="end"))
        el.append(txt(x0 - 6, yy + 15.0, "Yahoo", size=11.5, fill=INK, weight="600", anchor="end"))

        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=x0, y=ry, w=w_l, h=ex_h, c=NAVY_MID
        ))
        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=swx, y=ry, w=w_r, h=ex_h, c=NAVY
        ))
        if m["ex_l"] and w_l >= 60:
            el.append(txt(x0 + w_l / 2.0, ry + 14.0, m["ex_l"], size=11.5, fill="#FFFFFF", weight="600", anchor="middle"))
        if m["ex_r"] and w_r >= 52:
            el.append(txt(swx + w_r / 2.0, ry + 14.0, m["ex_r"], size=11.5, fill="#FFFFFF", weight="600", anchor="middle"))

        if m["miss"] == "left":
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=x0, y=yy, w=w_l, h=yah_h, c=CRIMSON
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}" stroke="{s}" stroke-width="0.8"/>'.format(
                x=swx, y=yy, w=w_r, h=yah_h, c=ALIGNED_BG, s=ALIGNED_STROKE
            ))
            if m["y_l"] and w_l >= 72:
                el.append(txt(x0 + w_l / 2.0, yy + 15.0, m["y_l"], size=11.5, fill="#FFFFFF", weight="700", anchor="middle"))
            if m["y_r"] and w_r >= 100:
                el.append(txt(swx + w_r / 2.0, yy + 15.0, m["y_r"], size=11.5, fill=BODY, weight="500", anchor="middle"))
        else:
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}" stroke="{s}" stroke-width="0.8"/>'.format(
                x=x0, y=yy, w=w_l, h=yah_h, c=ALIGNED_BG, s=ALIGNED_STROKE
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=swx, y=yy, w=w_r, h=yah_h, c=CRIMSON
            ))
            if m["y_l"] and w_l >= 100:
                el.append(txt(x0 + w_l / 2.0, yy + 15.0, m["y_l"], size=11.5, fill=BODY, weight="500", anchor="middle"))
            if m["y_r"] and w_r >= 50:
                el.append(txt(swx + w_r / 2.0, yy + 15.0, m["y_r"], size=11.5, fill="#FFFFFF", weight="700", anchor="middle"))

        # Switch marker
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.6"/>'.format(
            x=swx, y1=ry - 3, y2=yy + yah_h + 3, c=INK
        ))

        # Per-block bottom hairline & axis ticks on final block
        if idx == 2:
            el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.0"/>'.format(
                x0=x0, x1=x1, y=yy + yah_h + 6, c=BASELINE
            ))
            for yr in tick_years:
                gx = sx(datetime.date(yr, 1, 1))
                anch = "start" if yr == 2005 else ("end" if yr == 2026 else "middle")
                tx = x0 if yr == 2005 else (x1 if yr == 2026 else gx)
                el.append(txt(tx, yy + yah_h + 23, str(yr), size=11.5, fill=MUTED, anchor=anch))
        else:
            # Quiet year markers under intermediate tracks too for instant reading
            for yr in [2005, 2015, 2026]:
                gx = sx(datetime.date(yr, 1, 1))
                anch = "start" if yr == 2005 else ("end" if yr == 2026 else "middle")
                tx = x0 if yr == 2005 else (x1 if yr == 2026 else gx)
                el.append(txt(tx, yy + yah_h + 18, str(yr), size=11.5, fill=FAINT, anchor=anch))

    return svg_wrap(W, H, el, "Trading week calendar alignment, 2005 to 2026 (mobile)")


# =====================================================================
# FIGURE 2: Weekday Presence Matrix by Year (3 Panels, Desktop & Mobile)
# =====================================================================
def load_weekday_counts(data_dir):
    counts = collections.defaultdict(dict)
    with open(os.path.join(data_dir, "weekday_counts_by_year.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            counts[r["symbol"]][int(r["year"])] = r
    return counts


def exchange_traded(sym, yr, day):
    """Return True if the exchange officially traded on `day` during `yr`."""
    if sym == "LUMI.TA":
        return day in ({"Mon", "Tue", "Wed", "Thu", "Fri"} if yr >= 2026 else {"Sun", "Mon", "Tue", "Wed", "Thu"})
    if sym == "EMAAR.AE":
        return day in ({"Mon", "Tue", "Wed", "Thu", "Fri"} if yr >= 2022 else {"Sun", "Mon", "Tue", "Wed", "Thu"})
    if sym == "2010.SR":
        if yr <= 2012:
            return day in {"Sat", "Sun", "Mon", "Tue", "Wed"}
        if yr == 2013:
            return day in {"Sat", "Sun", "Mon", "Tue", "Wed", "Thu"}  # Sat in H1, Thu in H2
        return day in {"Sun", "Mon", "Tue", "Wed", "Thu"}
    return False


def cell_style(sym, yr, day, priced_count):
    """Determine semantic tile appearance from verified CSV count and exchange schedule."""
    traded = exchange_traded(sym, yr, day)
    if priced_count >= 30:
        return (NAVY, None, "")
    if priced_count >= 10:
        return (NAVY_MID, None, "")
    if traded:
        # Missing trading day! (0 priced rows, or 1 latest Friday for Dubai 2026)
        marker = "1" if priced_count == 1 else ""
        return (CRIMSON, None, marker)
    # Exchange closed on this weekday
    return (CLOSED_CELL, "#E2DFD7", "")


def build_fig2_desktop(data_dir):
    counts = load_weekday_counts(data_dir)
    W, H = 760, 316
    el = []

    # Clean top legend
    ky = 15.0
    key_items = [
        (0, NAVY, None, "Priced in Yahoo (30+ days/yr)", INK, "600"),
        (188, NAVY_MID, None, "Partial year (20 days)", MUTED, "500"),
        (332, CRIMSON, None, "Missing trading day (0 priced*)", CRIMSON, "700"),
        (536, CLOSED_CELL, "#D8D4CA", "Exchange closed", MUTED, "500"),
    ]
    for ix, fc, sc, lbl, tf, tw in key_items:
        st = ' stroke="{}" stroke-width="0.9"'.format(sc) if sc else ""
        el.append('  <rect x="{x}" y="{y:.1f}" width="11" height="10" rx="1" fill="{c}"{st}/>'.format(
            x=ix, y=ky - 8.5, c=fc, st=st
        ))
        el.append(txt(ix + 16, ky, lbl, size=10.8, fill=tf, weight=tw))

    el.append('  <line x1="0" y1="26" x2="{w}" y2="26" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

    days = ["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]
    panels = [
        {
            "sym": "LUMI.TA",
            "title": "Israel: Bank Leumi",
            "sub": "0 Sunday rows before Jan 2026",
            "years": list(range(2008, 2027)),
            "sw_idx": 18.0,  # boundary between 2025 (idx 17) and 2026 (idx 18)
            "sw_lbl": "Jan 2026",
            "miss_day": "Sun",
            "ticks": [2008, 2012, 2016, 2020, 2024],
        },
        {
            "sym": "EMAAR.AE",
            "title": "Dubai: Emaar",
            "sub": "0 Friday rows in 2022-25 (1 in 2026*)",
            "years": list(range(2010, 2027)),
            "sw_idx": 12.0,  # boundary between 2021 (idx 11) and 2022 (idx 12)
            "sw_lbl": "Jan 2022",
            "miss_day": "Fri",
            "ticks": [2010, 2014, 2018, 2022, 2026],
        },
        {
            "sym": "2010.SR",
            "title": "Saudi Arabia: SABIC",
            "sub": "0 Saturday rows before Jun 2013",
            "years": list(range(2010, 2027)),
            "sw_idx": 3.5,   # mid-2013 (center of idx 3 = 2013)
            "sw_lbl": "Jun 2013",
            "miss_day": "Sat",
            "ticks": [2010, 2014, 2018, 2022, 2026],
        },
    ]

    # Geometry: 3 clean panels side-by-side, each with its own left weekday column?
    # Better: show crisp weekday labels on leftmost panel AND highlight the missing day
    # directly at the left edge of panels 2 and 3 (or repeat concise 3-letter labels on all 3
    # panels so each panel is 100% self-contained without scanning across!).
    panel_gap = 24.0
    label_w = 32.0
    right_pad = 12.0
    panel_total_w = (W - right_pad - 2 * panel_gap) / 3.0  # ~233px each
    grid_w = panel_total_w - label_w                       # ~201px each
    top_y = 92.0
    row_h = 24.0
    cell_h = 19.0

    for idx, p in enumerate(panels):
        bx0 = idx * (panel_total_w + panel_gap)
        gx0 = bx0 + label_w
        gx1 = gx0 + grid_w

        # Panel heading & finding
        el.append(txt(bx0, 48, p["title"], size=13.0, fill=INK, weight="700"))
        el.append(txt(bx0, 64, p["sub"], size=10.8, fill=CRIMSON, weight="600"))

        n_yrs = len(p["years"])
        col_step = grid_w / n_yrs
        cell_w = col_step - 2.2

        # Draw rows (Sat -> Fri)
        for r_idx, day in enumerate(days):
            ry = top_y + r_idx * row_h
            is_miss = day == p["miss_day"]
            el.append(txt(
                gx0 - 6, ry + cell_h - 5.0, day,
                size=11.0, fill=CRIMSON if is_miss else MUTED,
                weight="700" if is_miss else "500", anchor="end"
            ))
            for c_idx, yr in enumerate(p["years"]):
                v = int(counts[p["sym"]].get(yr, {}).get(day + "_priced", 0))
                fc, sc, marker = cell_style(p["sym"], yr, day, v)
                cx = gx0 + c_idx * col_step + 1.1
                st = ' stroke="{}" stroke-width="0.6"'.format(sc) if sc else ""
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="1.2" fill="{c}"{st}/>'.format(
                    x=cx, y=ry, w=cell_w, h=cell_h, c=fc, st=st
                ))
                if marker:
                    el.append(txt(cx + cell_w / 2.0, ry + cell_h - 5.2, marker, size=9.5, fill="#FFFFFF", weight="700", anchor="middle"))

        # Switch marker line cleanly positioned
        swx = gx0 + p["sw_idx"] * col_step
        grid_bot = top_y + len(days) * row_h - (row_h - cell_h)
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.5"/>'.format(
            x=swx, y1=top_y - 6, y2=grid_bot + 4, c=INK
        ))
        el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="{c}"/>'.format(x=swx, y=top_y - 6, c=INK))
        sw_anch = "end" if p["sym"] == "LUMI.TA" else "middle"
        sw_tx = swx + 10 if sw_anch == "end" else swx
        el.append(txt(sw_tx, top_y - 11, p["sw_lbl"], size=10.5, fill=INK, weight="700", anchor=sw_anch))

        # X-axis year ticks
        for yr in p["ticks"]:
            c_idx = p["years"].index(yr)
            is_last = (c_idx == len(p["years"]) - 1)
            tx = gx1 if is_last else (gx0 + (c_idx + 0.5) * col_step)
            anch = "end" if is_last else "middle"
            el.append(txt(tx, grid_bot + 19, str(yr), size=10.8, fill=MUTED, anchor=anch))

    # Footnote explaining the 1 latest Friday in Dubai 2026
    el.append(txt(0, H - 6, "*Dubai 2026 includes 1 Friday row (the single most recent Friday, Dec 25, 2026); all earlier Fridays since Jan 2022 are absent.", size=10.5, fill=FAINT))
    return svg_wrap(W, H, el, "Weekday presence of priced daily rows by year, 2008 to 2026")


def build_fig2_mobile(data_dir):
    counts = load_weekday_counts(data_dir)
    W, H = 340, 774
    el = []

    # 2-row key at 11.5px
    ky1, ky2 = 14.0, 34.0
    el.append('  <rect x="0" y="{y:.1f}" width="11" height="10" rx="1" fill="{c}"/>'.format(y=ky1 - 8.5, c=NAVY))
    el.append(txt(16, ky1, "Priced (30+ days)", size=11.5, fill=INK, weight="600"))
    el.append('  <rect x="150" y="{y:.1f}" width="11" height="10" rx="1" fill="{c}"/>'.format(y=ky1 - 8.5, c=NAVY_MID))
    el.append(txt(166, ky1, "Partial (20 days)", size=11.5, fill=MUTED, weight="500"))

    el.append('  <rect x="0" y="{y:.1f}" width="11" height="10" rx="1" fill="{c}"/>'.format(y=ky2 - 8.5, c=CRIMSON))
    el.append(txt(16, ky2, "Missing day (0*)", size=11.5, fill=CRIMSON, weight="700"))
    el.append('  <rect x="150" y="{y:.1f}" width="11" height="10" rx="1" fill="{c}" stroke="#D8D4CA" stroke-width="0.9"/>'.format(y=ky2 - 8.5, c=CLOSED_CELL))
    el.append(txt(166, ky2, "Exchange closed", size=11.5, fill=MUTED, weight="500"))

    el.append('  <line x1="0" y1="45" x2="{w}" y2="45" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

    days = ["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]
    panels = [
        {
            "sym": "LUMI.TA",
            "title": "Israel: Bank Leumi (LUMI.TA)",
            "sub": "0 Sunday rows before Jan 2026",
            "years": list(range(2008, 2027)),
            "sw_idx": 18.0,
            "sw_lbl": "Jan 2026",
            "miss_day": "Sun",
            "ticks": [2008, 2012, 2016, 2020, 2024],
        },
        {
            "sym": "EMAAR.AE",
            "title": "Dubai: Emaar (EMAAR.AE)",
            "sub": "0 Friday rows in 2022-25 (1 in 2026*)",
            "years": list(range(2010, 2027)),
            "sw_idx": 12.0,
            "sw_lbl": "Jan 2022",
            "miss_day": "Fri",
            "ticks": [2010, 2014, 2018, 2022, 2026],
        },
        {
            "sym": "2010.SR",
            "title": "Saudi Arabia: SABIC (2010.SR)",
            "sub": "0 Saturday rows before Jun 2013",
            "years": list(range(2010, 2027)),
            "sw_idx": 3.5,
            "sw_lbl": "Jun 2013",
            "miss_day": "Sat",
            "ticks": [2010, 2014, 2018, 2022, 2026],
        },
    ]

    gx0, gx1 = 36.0, 336.0
    grid_w = gx1 - gx0
    row_h = 19.5
    cell_h = 16.0
    starts = [108.0, 336.0, 564.0]

    for idx, (p, top_y) in enumerate(zip(panels, starts)):
        if idx > 0:
            el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                y=top_y - 58, w=W, c=GRID
            ))
        el.append(txt(0, top_y - 38, p["title"], size=13.2, fill=INK, weight="700"))
        el.append(txt(0, top_y - 21, p["sub"], size=11.5, fill=CRIMSON, weight="600"))

        n_yrs = len(p["years"])
        col_step = grid_w / n_yrs
        cell_w = col_step - 2.4

        for r_idx, day in enumerate(days):
            ry = top_y + r_idx * row_h
            is_miss = day == p["miss_day"]
            el.append(txt(
                gx0 - 6, ry + cell_h - 3.5, day,
                size=11.5, fill=CRIMSON if is_miss else MUTED,
                weight="700" if is_miss else "500", anchor="end"
            ))
            for c_idx, yr in enumerate(p["years"]):
                v = int(counts[p["sym"]].get(yr, {}).get(day + "_priced", 0))
                fc, sc, marker = cell_style(p["sym"], yr, day, v)
                cx = gx0 + c_idx * col_step + 1.2
                st = ' stroke="{}" stroke-width="0.6"'.format(sc) if sc else ""
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="1.2" fill="{c}"{st}/>'.format(
                    x=cx, y=ry, w=cell_w, h=cell_h, c=fc, st=st
                ))
                if marker:
                    el.append(txt(cx + cell_w / 2.0, ry + cell_h - 3.5, marker, size=10.5, fill="#FFFFFF", weight="700", anchor="middle"))

        swx = gx0 + p["sw_idx"] * col_step
        grid_bot = top_y + len(days) * row_h - (row_h - cell_h)
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.6"/>'.format(
            x=swx, y1=top_y - 5, y2=grid_bot + 3, c=INK
        ))
        sw_anch = "end" if p["sym"] == "LUMI.TA" else "middle"
        sw_tx = gx1 if sw_anch == "end" else swx
        el.append(txt(sw_tx, top_y - 8, p["sw_lbl"], size=11.5, fill=INK, weight="700", anchor=sw_anch))

        for yr in p["ticks"]:
            c_idx = p["years"].index(yr)
            is_last = (c_idx == len(p["years"]) - 1)
            tx = gx1 if is_last else (gx0 + (c_idx + 0.5) * col_step)
            anch = "end" if is_last else "middle"
            el.append(txt(tx, grid_bot + 18, str(yr), size=11.5, fill=MUTED, anchor=anch))

    el.append(txt(0, H - 22, "*Dubai 2026 has 1 Friday row (Dec 25, the latest Friday).", size=11.5, fill=FAINT))
    el.append(txt(0, H - 5, "All earlier Fridays since Jan 2022 are absent.", size=11.5, fill=FAINT))
    return svg_wrap(W, H, el, "Weekday presence of priced daily rows by year (mobile)")


# =====================================================================
# FIGURE 3: Weekly vs Daily Volume Excess (Small-Multiple Column Panels)
# =====================================================================
def load_volume_csv(data_dir):
    out = collections.defaultdict(dict)
    with open(os.path.join(data_dir, "daily_vs_weekly_volume_by_year.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["symbol"]][int(r["year"])] = float(r["weekly_excess_pct"])
    return out


def fig3_bar_color(sym, yr):
    if sym == "EMAAR.AE":
        return CRIMSON if yr >= 2022 else SLATE
    if sym == "LUMI.TA":
        return CRIMSON if yr <= 2025 else SLATE
    if sym == "2010.SR":
        if yr <= 2012:
            return CRIMSON
        if yr == 2013:
            return CRIMSON_TRANS
        return SLATE
    return SLATE  # NBK.KW baseline


def build_fig3_panels(data_dir, mobile=False, social_mode=False):
    vol = load_volume_csv(data_dir)
    years = list(range(2008, 2027))  # 19 annual slots: 2008..2026
    n_yrs = len(years)
    ticks_x = [2008, 2011, 2014, 2017, 2020, 2023, 2026]
    ymin, ymax = -2.5, 29.0
    y_ticks = [0, 10, 20]

    panels = [
        {
            "sym": "EMAAR.AE",
            "title": "Dubai: Emaar (EMAAR.AE)",
            "sub": "Switched Jan 2022; missing Fridays since",
            "sub_col": CRIMSON,
            "sw_idx": 14.0,  # boundary between 2021 (13) and 2022 (14)
            "sw_lbl": "Jan 2022",
            "shade": (14.0, 19.0),
            "callout": ("+20% to +24%", 16.5, 25.0, CRIMSON, "middle"),
            "callout2": ("Aligned: within 1.5%", 7.2, 6.2, MUTED, "middle"),
        },
        {
            "sym": "LUMI.TA",
            "title": "Israel: Bank Leumi (LUMI.TA)",
            "sub": "Switched Jan 2026; missing Sundays before",
            "sub_col": CRIMSON,
            "sw_idx": 18.0,  # boundary between 2025 (17) and 2026 (18)
            "sw_lbl": "Jan 2026",
            "shade": (0.0, 18.0),
            "callout": ("+7% to +18% (2008-25)", 5.6, 23.8, CRIMSON, "middle"),
            "callout2": None,
        },
        {
            "sym": "2010.SR",
            "title": "Saudi Arabia: SABIC (2010.SR)",
            "sub": "Switched Jun 2013; missing Saturdays before",
            "sub_col": CRIMSON,
            "sw_idx": 5.5,   # mid-2013 (idx 5 = 2013)
            "sw_lbl": "Jun 2013",
            "shade": (2.0, 5.5),
            "callout": ("2013: +6.8%", 6.1, 12.2, CRIMSON, "start"),
            "callout2": ("Aligned: within 1%", 12.5, 6.2, MUTED, "middle"),
        },
        {
            "sym": "NBK.KW",
            "title": "Kuwait: NBK (NBK.KW)",
            "sub": "Comparison baseline: calendar aligned throughout",
            "sub_col": MUTED,
            "sw_idx": None,
            "sw_lbl": "",
            "shade": None,
            "callout": ("Weekly and daily match closely across all years", 9.5, 10.5, MUTED, "middle"),
            "callout2": None,
        },
    ]

    el = []

    if not mobile:
        W, H = (760, 412) if not social_mode else (760, 392)
        # Top compact inline key
        ky = 14.0
        el.append('  <rect x="0" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky - 8, c=CRIMSON))
        el.append(txt(16, ky, "Calendar mismatch year", size=11.0, fill=CRIMSON, weight="700"))
        el.append('  <rect x="168" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}" stroke="{s}" stroke-width="0.9"/>'.format(
            y=ky - 8, c=CRIMSON_TRANS, s=CRIMSON
        ))
        el.append(txt(184, ky, "Mid-year switch (Saudi 2013)", size=11.0, fill=BODY, weight="500"))
        el.append('  <rect x="366" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky - 8, c=SLATE))
        el.append(txt(382, ky, "Aligned calendar year", size=11.0, fill=MUTED, weight="500"))
        el.append('  <line x1="0" y1="25" x2="{w}" y2="25" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

        # 2x2 layout geometry
        col_gap = 34.0
        right_pad = 16.0
        left_axis = 38.0
        panel_w = (W - right_pad - col_gap) / 2.0  # 355px each
        plot_w = panel_w - left_axis               # 317px plot width
        row_tops = [76.0, 254.0]
        plot_h = 114.0
        step = plot_w / n_yrs                      # ~16.7px/year
        bar_w = step * 0.72                        # ~12.0px bar width

        for idx, p in enumerate(panels):
            col = idx % 2
            row = idx // 2
            bx0 = col * (panel_w + col_gap)
            px0 = bx0 + left_axis
            px1 = px0 + plot_w
            py0 = row_tops[row]
            py1 = py0 + plot_h

            def sy(v, y0=py0, y1=py1):
                return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0)

            # Panel heading & subtitle
            el.append(txt(bx0, py0 - 27, p["title"], size=13.0, fill=INK, weight="700"))
            el.append(txt(bx0, py0 - 11, p["sub"], size=10.8, fill=p["sub_col"], weight="500"))

            # Shaded mismatch background
            if p["shade"]:
                s0, s1 = p["shade"]
                sx_l = px0 + s0 * step
                sx_r = px0 + s1 * step
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>'.format(
                    x=sx_l, y=py0, w=sx_r - sx_l, h=py1 - py0, c=CRIMSON_TINT
                ))

            # Hairline horizontal gridlines + shared y-axis labels
            for tv in y_ticks:
                yy = sy(tv)
                is_zero = tv == 0
                el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="{sw}"/>'.format(
                    x0=px0, x1=px1, y=yy, c=BASELINE if is_zero else GRID, sw=1.1 if is_zero else 0.8
                ))
                lbl = "+{}%".format(tv) if tv > 0 else "0%"
                el.append(txt(px0 - 7, yy + 3.8, lbl, size=10.8, fill=MUTED, anchor="end"))

            # Vertical annual bars (ZERO diagonal connectors!)
            y_zero = sy(0.0)
            series = vol[p["sym"]]
            for j, yr in enumerate(years):
                if yr not in series:
                    continue
                v = series[yr]
                col_c = fig3_bar_color(p["sym"], yr)
                bx = px0 + j * step + (step - bar_w) / 2.0
                yv = sy(v)
                top = min(y_zero, yv)
                bh = max(1.4, abs(yv - y_zero))
                st = ' stroke="{}" stroke-width="1.0"'.format(CRIMSON) if (p["sym"] == "2010.SR" and yr == 2013) else ""
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"{st}/>'.format(
                    x=bx, y=top, w=bar_w, h=bh, c=col_c, st=st
                ))

            # Clean vertical switch line
            if p["sw_idx"] is not None:
                swx = px0 + p["sw_idx"] * step
                el.append('  <line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="1.2" stroke-dasharray="3,2.5"/>'.format(
                    x=swx, y0=py0, y1=py1, c=INK
                ))
                sw_anch = "end" if p["sym"] in ("LUMI.TA", "EMAAR.AE") else "start"
                sw_dx = -10 if p["sym"] == "LUMI.TA" else (-6 if sw_anch == "end" else 6)
                el.append(txt(swx + sw_dx, py0 + 13, p["sw_lbl"] + " switch", size=10.5, fill=INK, weight="700", anchor=sw_anch))

            # Direct clean horizontal annotations (never colliding with bars)
            if p["callout"]:
                ct, cx_i, cy_v, cc, ca = p["callout"]
                el.append(txt(px0 + cx_i * step, sy(cy_v), ct, size=10.6, fill=cc, weight="600", anchor=ca))
            if p["callout2"]:
                ct, cx_i, cy_v, cc, ca = p["callout2"]
                el.append(txt(px0 + cx_i * step, sy(cy_v), ct, size=10.4, fill=cc, weight="500", anchor=ca))

            # Highlight Israel 2026 drop cleanly in open headroom with generous padding from switch line
            if p["sym"] == "LUMI.TA":
                swx = px0 + p["sw_idx"] * step
                el.append(txt(swx - 10, py0 + 27, "2026*: +0.3%", size=10.4, fill=INK, weight="700", anchor="end"))

            # X-axis year ticks
            for yr in ticks_x:
                j = years.index(yr)
                is_last = (yr == 2026)
                tx = px1 + 6 if is_last else (px0 + (j + 0.5) * step)
                anch = "end" if is_last else "middle"
                yr_lbl = "2026*" if is_last else str(yr)
                el.append(txt(tx, py1 + 16, yr_lbl, size=10.6, fill=MUTED, anchor=anch))

        if not social_mode:
            el.append(txt(0, H - 6, "*2026 is a partial year through Dec 27 (Israel switched Jan 5, 2026). Dubai and Saudi Arabia Yahoo series start in 2010.", size=10.5, fill=FAINT))
    else:
        # Mobile: 4 stacked full-width panels (1 column x 4 rows)
        W, H = 340, 818
        ky1, ky2 = 14.0, 34.0
        el.append('  <rect x="0" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=CRIMSON))
        el.append(txt(16, ky1, "Mismatch year", size=11.5, fill=CRIMSON, weight="700"))
        el.append('  <rect x="134" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}" stroke="{s}" stroke-width="0.9"/>'.format(
            y=ky1 - 8, c=CRIMSON_TRANS, s=CRIMSON
        ))
        el.append(txt(150, ky1, "2013 switch (Saudi)", size=11.5, fill=BODY, weight="500"))
        el.append('  <rect x="0" y="{y:.1f}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky2 - 8, c=SLATE))
        el.append(txt(16, ky2, "Aligned calendar year", size=11.5, fill=MUTED, weight="500"))
        el.append('  <line x1="0" y1="45" x2="{w}" y2="45" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

        px0, px1 = 42.0, 336.0
        plot_w = px1 - px0
        plot_h = 104.0
        step = plot_w / n_yrs
        bar_w = step * 0.72
        starts = [100.0, 276.0, 452.0, 628.0]
        mob_ticks = [2008, 2012, 2016, 2020, 2026]

        for idx, (p, py0) in enumerate(zip(panels, starts)):
            if idx > 0:
                el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.7"/>'.format(
                    y=py0 - 46, w=W, c=GRID
                ))
            py1 = py0 + plot_h

            def sy(v, y0=py0, y1=py1):
                return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0)

            el.append(txt(0, py0 - 26, p["title"], size=13.2, fill=INK, weight="700"))
            el.append(txt(0, py0 - 10, p["sub"], size=11.5, fill=p["sub_col"], weight="500"))

            if p["shade"]:
                s0, s1 = p["shade"]
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>'.format(
                    x=px0 + s0 * step, y=py0, w=(s1 - s0) * step, h=plot_h, c=CRIMSON_TINT
                ))

            for tv in y_ticks:
                yy = sy(tv)
                is_zero = tv == 0
                el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="{sw}"/>'.format(
                    x0=px0, x1=px1, y=yy, c=BASELINE if is_zero else GRID, sw=1.1 if is_zero else 0.8
                ))
                lbl = "+{}%".format(tv) if tv > 0 else "0%"
                el.append(txt(px0 - 6, yy + 4.0, lbl, size=11.5, fill=MUTED, anchor="end"))

            y_zero = sy(0.0)
            series = vol[p["sym"]]
            for j, yr in enumerate(years):
                if yr not in series:
                    continue
                v = series[yr]
                col_c = fig3_bar_color(p["sym"], yr)
                bx = px0 + j * step + (step - bar_w) / 2.0
                yv = sy(v)
                top = min(y_zero, yv)
                bh = max(1.5, abs(yv - y_zero))
                st = ' stroke="{}" stroke-width="1.0"'.format(CRIMSON) if (p["sym"] == "2010.SR" and yr == 2013) else ""
                el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"{st}/>'.format(
                    x=bx, y=top, w=bar_w, h=bh, c=col_c, st=st
                ))

            if p["sw_idx"] is not None:
                swx = px0 + p["sw_idx"] * step
                el.append('  <line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="1.2" stroke-dasharray="3,2.5"/>'.format(
                    x=swx, y0=py0, y1=py1, c=INK
                ))
                sw_anch = "end" if p["sym"] in ("LUMI.TA", "EMAAR.AE") else "start"
                sw_dx = -9 if p["sym"] == "LUMI.TA" else (-6 if sw_anch == "end" else 6)
                el.append(txt(swx + sw_dx, py0 + 13, p["sw_lbl"] + " switch", size=11.5, fill=INK, weight="700", anchor=sw_anch))

            if p["sym"] == "2010.SR":
                el.append(txt(px0 + 6.3 * step, sy(11.0), "2013: +6.8%", size=11.5, fill=CRIMSON, weight="600"))
            elif p["sym"] == "LUMI.TA":
                swx = px0 + p["sw_idx"] * step
                el.append(txt(swx - 9, py0 + 29, "2026*: +0.3%", size=11.5, fill=INK, weight="700", anchor="end"))
            elif p["sym"] == "NBK.KW":
                el.append(txt(px0 + 9.5 * step, sy(11.0), "Aligned baseline across all years", size=11.5, fill=MUTED, anchor="middle"))

            for yr in mob_ticks:
                j = years.index(yr)
                tx = px0 + (j + 0.5) * step
                anch = "end" if yr == 2026 else "middle"
                yr_lbl = "2026*" if yr == 2026 else str(yr)
                el.append(txt(tx if yr != 2026 else px1, py1 + 17, yr_lbl, size=11.5, fill=MUTED, anchor=anch))

        el.append(txt(0, H - 30, "*2026 is partial through Dec 27 (Israel switched Jan 5, 2026).", size=11.5, fill=FAINT))
        el.append(txt(0, H - 13, "Dubai and Saudi Arabia Yahoo series start in 2010.", size=11.5, fill=FAINT))

    return svg_wrap(W, H, el, "Weekly vs daily volume excess by year across four markets")


# =====================================================================
# FIGURE 4: TA-125 Around October 8, 2023 (ZERO Diagonal Lines!)
# =====================================================================
def build_fig4_october(data_dir, mobile=False):
    with open(os.path.join(data_dir, "october_2023_ta125.json"), encoding="utf-8") as f:
        oct_ = json.load(f)
    daily_by_date = {r["date"]: r for r in oct_["daily_1d"]}
    wk = [b for b in oct_["weekly_1wk_short_window"] if b["bar_start_local"].startswith("2023-10-01")][0]
    sun_close = wk["c"]

    d_start = datetime.date(2023, 10, 2)
    all_dates = [d_start + datetime.timedelta(days=i) for i in range(11)]  # Mon 2 Oct .. Thu 12 Oct

    if not mobile:
        W, H = 760, 344
        x0, x1 = 56.0, 744.0
        y0, y1 = 44.0, 276.0
        ymin, ymax = 1690.0, 1930.0
    else:
        W, H = 340, 362
        x0, x1 = 46.0, 332.0
        y0, y1 = 68.0, 274.0
        ymin, ymax = 1690.0, 1935.0

    n_slots = len(all_dates)
    slot_w = (x1 - x0) / n_slots

    def sx(idx):
        return x0 + (idx + 0.5) * slot_w

    def sy(v):
        return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0)

    el = []

    # Top inline key
    if not mobile:
        ky = 15.0
        # Navy close dot + vertical range bar symbol
        el.append('  <line x1="6" y1="{y1:.1f}" x2="6" y2="{y2:.1f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'.format(
            y1=ky - 10, y2=ky + 2, c=NAVY_WHISKER
        ))
        el.append('  <circle cx="6" cy="{y:.1f}" r="4.2" fill="{c}"/>'.format(y=ky - 4, c=NAVY))
        el.append(txt(17, ky, "Yahoo daily close (with intraday high-low range)", size=11.0, fill=INK, weight="600"))

        dx = 304.0
        el.append('  <path d="M{x:.1f},{y1:.1f} L{x2:.1f},{y:.1f} L{x:.1f},{y2:.1f} L{x1:.1f},{y:.1f} Z" fill="{c}"/>'.format(
            x=dx, y=ky - 4, x1=dx - 5.2, x2=dx + 5.2, y1=ky - 9.2, y2=ky + 1.2, c=CRIMSON
        ))
        el.append(txt(dx + 11, ky, "Sunday Oct 8 close from short-window weekly bar (omitted from daily)", size=11.0, fill=CRIMSON, weight="600"))
        el.append('  <line x1="0" y1="27" x2="{w}" y2="27" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))
    else:
        ky1, ky2 = 14.0, 34.0
        el.append('  <line x1="5" y1="{y1:.1f}" x2="5" y2="{y2:.1f}" stroke="{c}" stroke-width="2.8" stroke-linecap="round"/>'.format(
            y1=ky1 - 9, y2=ky1 + 2, c=NAVY_WHISKER
        ))
        el.append('  <circle cx="5" cy="{y:.1f}" r="4.0" fill="{c}"/>'.format(y=ky1 - 3.5, c=NAVY))
        el.append(txt(15, ky1, "Yahoo daily close & range", size=11.5, fill=INK, weight="600"))

        el.append('  <path d="M5,{y1:.1f} L10,{y:.1f} L5,{y2:.1f} L0,{y:.1f} Z" fill="{c}"/>'.format(
            y=ky2 - 3.5, y1=ky2 - 8.5, y2=ky2 + 1.5, c=CRIMSON
        ))
        el.append(txt(15, ky2, "Sun Oct 8 weekly bar close (omitted)", size=11.5, fill=CRIMSON, weight="600"))
        el.append('  <line x1="0" y1="45" x2="{w}" y2="45" stroke="{c}" stroke-width="0.8"/>'.format(w=W, c=GRID))

    # Highlighted empty slot for Sunday Oct 8 (idx = 6)
    sun_idx = 6
    sun_x = sx(sun_idx)
    slot_l = x0 + sun_idx * slot_w + (3.0 if not mobile else 1.5)
    slot_r = x0 + (sun_idx + 1) * slot_w - (3.0 if not mobile else 1.5)
    el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>'.format(
        x=slot_l, y=y0, w=slot_r - slot_l, h=y1 - y0, c=CRIMSON_TINT
    ))
    el.append('  <line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="1.0" stroke-dasharray="3,2.5"/>'.format(
        x=slot_l, y0=y0, y1=y1, c=CRIMSON_LINE
    ))
    el.append('  <line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="1.0" stroke-dasharray="3,2.5"/>'.format(
        x=slot_r, y0=y0, y1=y1, c=CRIMSON_LINE
    ))

    # Subtle neutral shading on Fri 6 (null) and Sat 7 (weekend) so the 3-day gap structure is instantly clear
    fri_l = x0 + 4 * slot_w + (3.0 if not mobile else 1.5)
    sat_r = x0 + 6 * slot_w - (3.0 if not mobile else 1.5)
    el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#F6F5F1"/>'.format(
        x=fri_l, y=y0, w=sat_r - fri_l, h=y1 - y0
    ))

    # Hairline horizontal gridlines ONLY
    for tv in [1700, 1750, 1800, 1850, 1900]:
        yy = sy(tv)
        el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
            x0=x0, x1=x1, y=yy, c=GRID
        ))
        el.append(txt(x0 - 8, yy + 4.0, "{:,}".format(tv), size=11.0 if not mobile else 11.5, fill=MUTED, anchor="end"))

    # Bottom axis baseline
    el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.1"/>'.format(
        x0=x0, x1=x1, y=y1, c=BASELINE
    ))

    # Top labels for weekend/missing slots (strictly horizontal!)
    if not mobile:
        el.append(txt((fri_l + sat_r) / 2.0, y0 + 15, "TASE closed (Fri null row)", size=10.2, fill=FAINT, weight="500", anchor="middle"))
        el.append(txt(sun_x, y0 + 15, "Missing", size=10.8, fill=CRIMSON, weight="700", anchor="middle"))
        el.append(txt(sun_x, y0 + 28, "daily row", size=10.2, fill=CRIMSON, weight="500", anchor="middle"))
    else:
        el.append(txt(sun_x, y0 - 5, "Missing", size=11.5, fill=CRIMSON, weight="700", anchor="middle"))

    # Plot discrete daily High-Low range bars + Close dots (ZERO diagonal lines!)
    for idx, dt in enumerate(all_dates):
        ds = dt.isoformat()
        row = daily_by_date.get(ds)
        if not row or row["c"] is None:
            continue
        cx = sx(idx)
        yh = sy(row["h"])
        yl = sy(row["l"])
        yc = sy(row["c"])
        # Vertical intraday High-Low bar
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/>'.format(
            x=cx, y1=yh, y2=yl, c=NAVY_WHISKER, sw=3.6 if not mobile else 3.0
        ))
        # Crisp close dot
        r_dot = 5.4 if not mobile else 4.6
        el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" stroke="#FFFFFF" stroke-width="1.5"/>'.format(
            x=cx, y=yc, r=r_dot, c=NAVY
        ))
        # Value labels (strictly horizontal, directly above H whisker or below L whisker)
        val_txt = "{:,.0f}".format(row["c"])
        if not mobile:
            # Place above high whisker for all 8 trading days (generous 62px column width!)
            el.append(txt(cx, yh - 8, val_txt, size=10.8, fill=NAVY, weight="600", anchor="middle"))
        else:
            # All anchor labels consistently ABOVE their dot/whisker with clear spacing!
            if idx in (0, 3):
                el.append(txt(cx, yh - 8, val_txt, size=11.5, fill=NAVY, weight="600", anchor="middle"))
            elif idx == 7:
                # Mon 9 Oct (1,747): placed cleanly above its high whisker (clear of Sun 8 dashed border & Tue 10 dot)
                el.append(txt(cx + 1, yh - 10, val_txt, size=11.5, fill=NAVY, weight="600", anchor="middle"))
            elif idx == 10:
                # Thu 12 Oct (1,738): right-aligned to x1+3 above its high whisker (clear of Wed 11 whisker)
                el.append(txt(x1 + 3, yh - 10, val_txt, size=11.5, fill=NAVY, weight="600", anchor="end"))

    # Crimson diamond for Sunday Oct 8 weekly bar close (1,734.55)
    sun_y = sy(sun_close)
    rd = 7.4 if not mobile else 6.6
    diamond = "M{x:.1f},{y1:.1f} L{x2:.1f},{y:.1f} L{x:.1f},{y2:.1f} L{x1:.1f},{y:.1f} Z".format(
        x=sun_x, y=sun_y, x1=sun_x - rd, x2=sun_x + rd, y1=sun_y - rd, y2=sun_y + rd
    )
    el.append('  <path d="{d}" fill="{c}" stroke="#FFFFFF" stroke-width="1.6"/>'.format(d=diamond, c=CRIMSON))

    # Strictly HORIZONTAL direct label placed in the open space to the left of Sunday Oct 8!
    if not mobile:
        tick_r = sun_x - rd - 3
        tick_l = slot_l - 12
        el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
            x1=tick_l, x2=tick_r, y=sun_y, c=CRIMSON
        ))
        lx = tick_l - 8
        el.append(txt(lx, sun_y - 2, "Sun 8 Oct: 1,734.55", size=12.5, fill=CRIMSON, weight="700", anchor="end"))
        el.append(txt(lx, sun_y + 13, "Short-window weekly bar close", size=11.0, fill=INK, weight="500", anchor="end"))
        el.append(txt(lx, sun_y + 27, "(absent from Yahoo daily series)", size=10.6, fill=MUTED, anchor="end"))
    else:
        tick_r = sun_x - rd - 2
        tick_l = slot_l - 8
        el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
            x1=tick_l, x2=tick_r, y=sun_y, c=CRIMSON
        ))
        lx = tick_l - 5
        el.append(txt(lx, sun_y - 2, "Sun 8: 1,734.55", size=12.2, fill=CRIMSON, weight="700", anchor="end"))
        el.append(txt(lx, sun_y + 13, "Weekly bar close", size=11.5, fill=INK, weight="500", anchor="end"))

    # X-axis labels
    if not mobile:
        for idx, dt in enumerate(all_dates):
            cx = sx(idx)
            is_sun = idx == sun_idx
            is_fri = dt.weekday() == 4
            is_sat = dt.weekday() == 5
            col = CRIMSON if is_sun else (FAINT if (is_fri or is_sat) else MUTED)
            wt = "700" if is_sun else "500"
            el.append(txt(cx, y1 + 17, dt.strftime("%a"), size=10.8, fill=col, weight=wt, anchor="middle"))
            el.append(txt(cx, y1 + 31, dt.strftime("%-d Oct"), size=10.8, fill=col, weight=wt, anchor="middle"))
            if is_fri:
                el.append(txt(cx, y1 + 45, "(null row)", size=10.2, fill=FAINT, anchor="middle"))
            elif is_sat:
                el.append(txt(cx, y1 + 45, "(closed)", size=10.2, fill=FAINT, anchor="middle"))
            elif is_sun:
                el.append(txt(cx, y1 + 45, "(missing)", size=10.4, fill=CRIMSON, weight="700", anchor="middle"))
        el.append(txt(0, H - 5, "Note: Fri 6 Oct appears as an empty (null) row in Yahoo daily data; Sun 8 Oct has no daily row at all.", size=10.5, fill=FAINT))
    else:
        for idx in [0, 2, 4, 6, 8, 10]:
            dt = all_dates[idx]
            cx = sx(idx)
            is_sun = idx == sun_idx
            col = CRIMSON if is_sun else MUTED
            wt = "700" if is_sun else "500"
            wd = "Fri*" if dt.weekday() == 4 else dt.strftime("%a")
            el.append(txt(cx, y1 + 18, wd, size=11.5, fill=col, weight=wt, anchor="middle"))
            el.append(txt(cx, y1 + 33, dt.strftime("%-d Oct"), size=11.5, fill=col, weight=wt, anchor="middle"))
        el.append(txt(0, H - 24, "*Fri 6 Oct is listed as a null row in Yahoo daily data.", size=11.5, fill=FAINT))
        el.append(txt(0, H - 7, "Sun 8 Oct has no row in Yahoo daily history.", size=11.5, fill=CRIMSON, weight="500"))

    return svg_wrap(W, H, el, "TA-125 daily closes around Sunday October 8, 2023")


# =====================================================================
# FIGURE 5: Dubai Top 10 Volatility Comparison (Economist Dumbbell Chart)
# =====================================================================
def load_dubai_top10(data_dir):
    by_sym = {}
    with open(os.path.join(data_dir, "dubai_top10_volatility.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by_sym[r["symbol"]] = {
                "symbol": r["symbol"],
                "official": float(r["official_annualized_vol_pct"]),
                "yahoo": float(r["yahoo_annualized_vol_pct"]),
                "diff": float(r["difference_pct"]),
            }
    return [by_sym[s] for s in TOP10_ORDER]


def build_fig5_volatility(data_dir, mobile=False):
    rows = load_dubai_top10(data_dir)
    xmin, xmax = 19.0, 43.0
    ticks = [20, 25, 30, 35, 40]
    el = []

    if not mobile:
        W, H = 760, 342
        px0, px1 = 130.0, 514.0
        col_off = 594.0
        col_yah = 668.0
        col_dif = 754.0

        def sx(v):
            return px0 + ((v - xmin) / (xmax - xmin)) * (px1 - px0)

        # Top inline legend
        ky = 15.0
        el.append('  <circle cx="6" cy="{y:.1f}" r="5.0" fill="{c}"/>'.format(y=ky - 4, c=NAVY))
        el.append(txt(17, ky, "Official DFM volatility", size=11.2, fill=INK, weight="600"))
        el.append('  <circle cx="164" cy="{y:.1f}" r="5.0" fill="{c}"/>'.format(y=ky - 4, c=CRIMSON))
        el.append(txt(175, ky, "Yahoo Finance daily volatility", size=11.2, fill=CRIMSON, weight="600"))
        el.append('  <line x1="354" y1="{y:.1f}" x2="374" y2="{y:.1f}" stroke="{c}" stroke-width="3.2" stroke-linecap="round"/>'.format(
            y=ky - 4, c=CRIMSON
        ))
        el.append(txt(381, ky, "Inflation from missing Fridays", size=11.2, fill=MUTED, weight="500"))

        # Column header row
        hy = 46.0
        el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
            y=hy - 16, w=W, c=INK
        ))
        el.append(txt(0, hy, "Stock", size=11.2, fill=MUTED, weight="700"))
        for tv in ticks:
            el.append(txt(sx(tv), hy, "{}%".format(tv), size=11.0, fill=MUTED, weight="600", anchor="middle"))
        el.append(txt(col_off, hy, "Official", size=11.2, fill=NAVY, weight="700", anchor="end"))
        el.append(txt(col_yah, hy, "Yahoo", size=11.2, fill=CRIMSON, weight="700", anchor="end"))
        el.append(txt(col_dif, hy, "Difference", size=11.2, fill=CRIMSON, weight="700", anchor="end"))
        el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.9"/>'.format(
            y=hy + 9, w=W, c=INK
        ))

        top_y = hy + 10.0
        row_h = 27.0
        bot_y = top_y + len(rows) * row_h

        # Alternating subtle row shading
        for i in range(len(rows)):
            if i % 2 == 1:
                el.append('  <rect x="0" y="{y:.1f}" width="{w}" height="{h:.1f}" fill="{c}"/>'.format(
                    y=top_y + i * row_h, w=W, h=row_h, c=ROW_ALT
                ))

        # Vertical hairline gridlines across dumbbell track
        for tv in ticks:
            gx = sx(tv)
            el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                x=gx, y1=top_y, y2=bot_y, c=GRID
            ))

        # Plot each stock row
        for i, r in enumerate(rows):
            ym = top_y + (i + 0.5) * row_h
            # Row divider
            if i > 0:
                el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.6"/>'.format(
                    y=top_y + i * row_h, w=W, c=GRID
                ))

            el.append(txt(0, ym + 4.2, r["symbol"], size=11.8, fill=INK, weight="700"))

            x_off = sx(r["official"])
            x_yah = sx(r["yahoo"])
            # Subtle full-width guide rail behind dots
            el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.0" opacity="0.5"/>'.format(
                x1=px0, x2=px1, y=ym, c=GRID
            ))
            # Crimson connector bar
            el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="3.4"/>'.format(
                x1=x_off, x2=x_yah, y=ym, c=CRIMSON
            ))
            # Official navy dot
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="5.4" fill="{c}" stroke="#FFFFFF" stroke-width="1.3"/>'.format(
                x=x_off, y=ym, c=NAVY
            ))
            # Yahoo crimson dot
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="5.4" fill="{c}" stroke="#FFFFFF" stroke-width="1.3"/>'.format(
                x=x_yah, y=ym, c=CRIMSON
            ))

            # Aligned exact numeric readout
            el.append(txt(col_off, ym + 4.2, "{:.2f}%".format(r["official"]), size=11.8, fill=BODY, weight="500", anchor="end"))
            el.append(txt(col_yah, ym + 4.2, "{:.2f}%".format(r["yahoo"]), size=11.8, fill=INK, weight="600", anchor="end"))
            el.append(txt(col_dif, ym + 4.2, "{:+.1f}%".format(r["diff"]), size=12.0, fill=CRIMSON, weight="700", anchor="end"))

        # Crisp bottom rule
        el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
            y=bot_y, w=W, c=INK
        ))
    else:
        # Mobile (340px): generous 2-tier rows so every value label sits on clean white space
        # completely clear of vertical gridlines, dumbbell lines, and dots!
        W, H = 340, 588
        px0, px1 = 8.0, 332.0

        def sx(v):
            return px0 + ((v - xmin) / (xmax - xmin)) * (px1 - px0)

        # Top legend
        ky = 14.0
        el.append('  <circle cx="5" cy="{y:.1f}" r="4.6" fill="{c}"/>'.format(y=ky - 4, c=NAVY))
        el.append(txt(15, ky, "Official DFM", size=11.5, fill=INK, weight="600"))
        el.append('  <circle cx="114" cy="{y:.1f}" r="4.6" fill="{c}"/>'.format(y=ky - 4, c=CRIMSON))
        el.append(txt(124, ky, "Yahoo daily", size=11.5, fill=CRIMSON, weight="600"))
        el.append(txt(W, ky, "Diff.", size=11.5, fill=CRIMSON, weight="700", anchor="end"))

        # Scale header
        hy = 44.0
        el.append('  <line x1="0" y1="26" x2="{w}" y2="26" stroke="{c}" stroke-width="1.2"/>'.format(w=W, c=INK))
        for tv in ticks:
            el.append(txt(sx(tv), hy, "{}%".format(tv), size=11.5, fill=MUTED, weight="600", anchor="middle"))
        el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.9"/>'.format(
            y=hy + 8, w=W, c=INK
        ))

        top_y = hy + 9.0
        row_h = 52.0
        bot_y = top_y + len(rows) * row_h

        for i, r in enumerate(rows):
            ry = top_y + i * row_h
            if i > 0:
                el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="0.7"/>'.format(
                    y=ry, w=W, c=GRID
                ))

            # Upper label tier on pure clean white space (NO gridlines crossing text!)
            el.append(txt(0, ry + 18.0, r["symbol"], size=12.0, fill=INK, weight="700"))
            el.append(txt(118, ry + 18.0, "{:.2f}% to {:.2f}%".format(r["official"], r["yahoo"]), size=11.5, fill=MUTED, weight="500"))
            el.append(txt(W, ry + 18.0, "{:+.1f}%".format(r["diff"]), size=12.2, fill=CRIMSON, weight="700", anchor="end"))

            # Lower dumbbell track band with crisp local scale ticks & generous clearance above and below
            ym = ry + 38.0
            for tv in ticks:
                gx = sx(tv)
                el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                    x=gx, y1=ym - 8.5, y2=ym + 8.5, c=GRID
                ))

            x_off = sx(r["official"])
            x_yah = sx(r["yahoo"])
            el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
                x1=px0, x2=px1, y=ym, c="#EAE7E0"
            ))
            el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="3.4"/>'.format(
                x1=x_off, x2=x_yah, y=ym, c=CRIMSON
            ))
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="5.0" fill="{c}" stroke="#FFFFFF" stroke-width="1.3"/>'.format(
                x=x_off, y=ym, c=NAVY
            ))
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="5.0" fill="{c}" stroke="#FFFFFF" stroke-width="1.3"/>'.format(
                x=x_yah, y=ym, c=CRIMSON
            ))

        el.append('  <line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}" stroke="{c}" stroke-width="1.2"/>'.format(
            y=bot_y, w=W, c=INK
        ))

    return svg_wrap(W, H, el, "Dubai top 10 stocks annualized volatility: official DFM vs Yahoo Finance daily")


def main():
    data_dir = find_data_dir()
    out_dir = HERE
    os.makedirs(out_dir, exist_ok=True)
    outputs = {
        "fig1_calendar_timeline.svg": build_fig1_desktop(),
        "fig1_calendar_timeline_mobile.svg": build_fig1_mobile(),
        "fig2_weekday_rows.svg": build_fig2_desktop(data_dir),
        "fig2_weekday_rows_mobile.svg": build_fig2_mobile(data_dir),
        "fig3_weekly_volume.svg": build_fig3_panels(data_dir, mobile=False),
        "fig3_weekly_volume_mobile.svg": build_fig3_panels(data_dir, mobile=True),
        "fig4_october_2023.svg": build_fig4_october(data_dir, mobile=False),
        "fig4_october_2023_mobile.svg": build_fig4_october(data_dir, mobile=True),
        "fig5_dubai_volatility.svg": build_fig5_volatility(data_dir, mobile=False),
        "fig5_dubai_volatility_mobile.svg": build_fig5_volatility(data_dir, mobile=True),
    }
    for fn, content in outputs.items():
        assert "\u2014" not in content, "Em dash U+2014 in " + fn
        assert "\u2013" not in content, "En dash U+2013 in " + fn
        path = os.path.join(out_dir, fn)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Wrote {} ({:,} bytes)".format(fn, len(content)))


if __name__ == "__main__":
    main()
