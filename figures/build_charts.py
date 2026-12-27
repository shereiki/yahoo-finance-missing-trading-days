#!/usr/bin/env python3
"""Custom editorial SVG chart generator (FT / Economist / Reuters style, stdlib only).

Reads derived summary files from input/derived/ (or ../data/ when run inside the
GitHub package) and writes publication-grade desktop and mobile SVGs.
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
    os.path.abspath(os.path.join(HERE, "..", "..", "input", "derived")),
]

# Editorial palette
INK = "#11131A"
MUTED = "#5A5F6D"
FAINT = "#8A8F9D"
GRID = "#E6E3DC"
AXIS = "#C8C4BA"
NAVY = "#1D254F"
CRIMSON = "#B5322A"
CRIMSON_TINT = "#FBF0EE"
OCHRE = "#A66E1B"
SLATE_LINE = "#9A9EA8"
EX_BEFORE = "#D6DDE8"
EX_AFTER = "#A2B2CC"
ALIGNED_FILL = "#E5E9EF"
SLATE_DAYS = ["#D7DCE4", "#C8D0DC", "#B8C2D2", "#A8B4C7"]  # Mon, Tue, Wed, Thu

SANS = "'Inter Tight', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"


def find_data_dir():
    for cand in DEFAULT_DATA_CANDIDATES:
        if os.path.exists(os.path.join(cand, "weekday_counts_by_year.csv")):
            return cand
    raise FileNotFoundError("Could not locate derived CSV/JSON data directory")


def svg_wrap(w, h, body):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        'width="{w}" height="{h}" role="img">\n'
        '  <style>\n'
        '    text {{ font-family: {sans}; }}\n'
        '  </style>\n'
        '{body}\n'
        '</svg>\n'
    ).format(w=w, h=h, sans=SANS, body="\n".join(body))


def txt(x, y, s, size=10.5, fill=INK, weight="400", anchor="start", style=""):
    extra = ' font-style="{}"'.format(style) if style else ""
    return (
        '  <text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
        'fill="{fill}" text-anchor="{anchor}"{extra}>{s}</text>'
    ).format(x=x, y=y, size=size, weight=weight, fill=fill, anchor=anchor, extra=extra, s=escape(str(s)))


# =====================================================================
# CHART 1: Trading week calendar alignment (Desktop SVG)
# =====================================================================
def build_fig1_desktop():
    W, H = 680, 268
    x0, x1 = 132.0, 598.0
    start = datetime.date(2005, 1, 1)
    end = datetime.date(2026, 12, 31)
    span_days = float((end - start).days)

    def sx(d):
        return x0 + ((d - start).days / span_days) * (x1 - x0)

    el = []
    # Inline key at top right (aligned with timeline)
    ky = 14
    el.append('  <rect x="132" y="{y}" width="11" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=EX_AFTER))
    el.append(txt(148, ky, "Exchange trading week", size=9.8, fill=MUTED, weight="500"))
    el.append('  <rect x="274" y="{y}" width="11" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=ALIGNED_FILL))
    el.append(txt(290, ky, "Yahoo daily matches exchange", size=9.8, fill=MUTED, weight="500"))
    el.append('  <rect x="448" y="{y}" width="11" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=CRIMSON))
    el.append(txt(464, ky, "Yahoo daily omits 1 trading day/week", size=9.8, fill=CRIMSON, weight="600"))

    # Subtle vertical year guide lines behind tracks
    tick_years = [2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026]
    for yr in tick_years:
        gx = sx(datetime.date(yr, 1, 1))
        el.append('  <line x1="{x:.1f}" y1="32" x2="{x:.1f}" y2="236" stroke="{g}" stroke-width="0.8"/>'.format(x=gx, g=GRID))
        el.append(txt(gx, 253, str(yr), size=9.8, fill=MUTED, anchor="middle"))

    markets = [
        {
            "name": "Israel (TASE)",
            "sub": "Switched Jan 2026",
            "sw": datetime.date(2026, 1, 5),
            "ex_left": "Sun to Thu",
            "ex_right": "Mon to Fri",
            "y_left": "Missing Sundays (Yahoo uses Mon to Fri)",
            "y_right": "Aligned",
            "miss": "left",
        },
        {
            "name": "Dubai (DFM)",
            "sub": "Switched Jan 2022",
            "sw": datetime.date(2022, 1, 3),
            "ex_left": "Sun to Thu",
            "ex_right": "Mon to Fri",
            "y_left": "Aligned (Yahoo uses Sun to Thu)",
            "y_right": "Missing Fridays",
            "miss": "right",
        },
        {
            "name": "Saudi Arabia",
            "sub": "Switched Jun 2013",
            "sw": datetime.date(2013, 6, 29),
            "ex_left": "Sat to Wed",
            "ex_right": "Sun to Thu",
            "y_left": "Missing Saturdays",
            "y_right": "Aligned (Yahoo uses Sun to Thu)",
            "miss": "left",
        },
    ]

    row_ys = [52.0, 120.0, 188.0]
    ex_h = 16.0
    yah_h = 19.0
    gap = 4.0

    for m, ry in zip(markets, row_ys):
        swx = sx(m["sw"])
        # Left market label
        el.append(txt(0, ry + 13, m["name"], size=11.2, fill=INK, weight="700"))
        el.append(txt(0, ry + 27, m["sub"], size=9.4, fill=MUTED, weight="400"))

        # Exchange track (top bar)
        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=x0, y=ry, w=swx - x0, h=ex_h, c=EX_BEFORE
        ))
        el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
            x=swx, y=ry, w=x1 - swx, h=ex_h, c=EX_AFTER
        ))
        el.append(txt((x0 + swx) / 2.0, ry + 11.5, m["ex_left"], size=9.4, fill=NAVY, weight="500", anchor="middle"))
        if (x1 - swx) >= 62:
            el.append(txt((swx + x1) / 2.0, ry + 11.5, m["ex_right"], size=9.4, fill=NAVY, weight="600", anchor="middle"))
        else:
            # Place cleanly outside right with subtle tick pointer
            el.append('  <line x1="{x1:.1f}" y1="{ym:.1f}" x2="{x2:.1f}" y2="{ym:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                x1=x1 + 2, x2=x1 + 8, ym=ry + ex_h / 2.0, c=NAVY
            ))
            el.append(txt(x1 + 11, ry + 11.5, m["ex_right"], size=9.4, fill=NAVY, weight="600"))

        # Yahoo daily track (bottom bar)
        yy = ry + ex_h + gap
        if m["miss"] == "left":
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=x0, y=yy, w=swx - x0, h=yah_h, c=CRIMSON
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=swx, y=yy, w=x1 - swx, h=yah_h, c=ALIGNED_FILL
            ))
            el.append(txt((x0 + swx) / 2.0, yy + 13.0, m["y_left"], size=9.5, fill="#FFFFFF", weight="600", anchor="middle"))
            if (x1 - swx) >= 62:
                el.append(txt((swx + x1) / 2.0, yy + 13.0, m["y_right"], size=9.4, fill=MUTED, weight="500", anchor="middle"))
            else:
                el.append('  <line x1="{x1:.1f}" y1="{ym:.1f}" x2="{x2:.1f}" y2="{ym:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
                    x1=x1 + 2, x2=x1 + 8, ym=yy + yah_h / 2.0, c=FAINT
                ))
                el.append(txt(x1 + 11, yy + 13.0, m["y_right"], size=9.4, fill=MUTED, weight="500"))
        else:
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=x0, y=yy, w=swx - x0, h=yah_h, c=ALIGNED_FILL
            ))
            el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" fill="{c}"/>'.format(
                x=swx, y=yy, w=x1 - swx, h=yah_h, c=CRIMSON
            ))
            el.append(txt((x0 + swx) / 2.0, yy + 13.0, m["y_left"], size=9.4, fill=MUTED, weight="500", anchor="middle"))
            el.append(txt((swx + x1) / 2.0, yy + 13.0, m["y_right"], size=9.5, fill="#FFFFFF", weight="600", anchor="middle"))

        # Crisp switch marker line across both tracks with date above
        el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.3"/>'.format(
            x=swx, y1=ry - 4, y2=yy + yah_h + 3, c=INK
        ))
        el.append(txt(swx, ry - 7, m["sw"].strftime("%b %Y"), size=9.2, fill=INK, weight="600", anchor="middle"))

    # Bottom hairline axis
    el.append('  <line x1="{x0:.1f}" y1="236" x2="{x1:.1f}" y2="236" stroke="{c}" stroke-width="1"/>'.format(x0=x0, x1=x1, c=AXIS))
    return svg_wrap(W, H, el)


# =====================================================================
# CHART 2: Priced daily rows by weekday & year (Desktop 3-up + Mobile stacked)
# =====================================================================
def load_weekday_counts(data_dir):
    counts = collections.defaultdict(dict)
    with open(os.path.join(data_dir, "weekday_counts_by_year.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            counts[r["symbol"]][int(r["year"])] = r
    return counts


def build_fig2_desktop(data_dir):
    counts = load_weekday_counts(data_dir)
    W, H = 680, 276
    el = []

    # Compact 4-swatch editorial key at top left (including explicit Saturday: 0 priced rows)
    ky = 12
    el.append('  <rect x="0" y="{y}" width="10" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=NAVY))
    el.append(txt(15, ky, "Sunday", size=9.8, fill=INK, weight="600"))
    el.append('  <rect x="66" y="{y}" width="10" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=SLATE_DAYS[2]))
    el.append(txt(81, ky, "Mon to Thu", size=9.8, fill=MUTED, weight="500"))
    el.append('  <rect x="148" y="{y}" width="10" height="8" rx="1" fill="{c}"/>'.format(y=ky - 7, c=CRIMSON))
    el.append(txt(163, ky, "Friday", size=9.8, fill=CRIMSON, weight="600"))
    el.append('  <rect x="208" y="{y}" width="10" height="8" rx="1" fill="none" stroke="{c}" stroke-width="1.2" stroke-dasharray="2.5,1.5"/>'.format(y=ky - 7, c=OCHRE))
    el.append(txt(223, ky, "Saturday (0 priced rows in all years)", size=9.8, fill=OCHRE, weight="600"))

    panels = [
        ("LUMI.TA", "Israel: Bank Leumi", "No Sundays; Fridays start 2026", list(range(2008, 2027))),
        ("EMAAR.AE", "Dubai: Emaar", "Sundays stop after 2021; no Fridays", list(range(2010, 2027))),
        ("2010.SR", "Saudi Arabia: SABIC", "No Saturdays in any year", list(range(2010, 2027))),
    ]

    top_y = 70.0
    bot_y = 248.0
    max_v = 285.0
    y_ticks = [0, 50, 100, 150, 200, 250]

    def sy(v):
        return bot_y - (v / max_v) * (bot_y - top_y)

    # Panel geometry
    left_pad = 34.0
    panel_gap = 22.0
    panel_w = (W - left_pad - 2 * panel_gap - 4.0) / 3.0

    # Y-axis labels on leftmost panel only
    for tv in y_ticks:
        yy = sy(tv)
        el.append(txt(26, yy + 3.5, str(tv), size=9.4, fill=MUTED, anchor="end"))

    day_order = [("Sun", NAVY), ("Mon", SLATE_DAYS[0]), ("Tue", SLATE_DAYS[1]), ("Wed", SLATE_DAYS[2]), ("Thu", SLATE_DAYS[3]), ("Fri", CRIMSON)]

    for idx, (sym, title, note, years) in enumerate(panels):
        px0 = left_pad + idx * (panel_w + panel_gap)
        px1 = px0 + panel_w

        # Title & finding subtitle
        el.append(txt(px0, 38, title, size=11.0, fill=INK, weight="700"))
        el.append(txt(px0, 52, note, size=9.2, fill=CRIMSON, weight="500"))

        # Gridlines
        for tv in y_ticks:
            yy = sy(tv)
            stroke = AXIS if tv == 0 else GRID
            sw = 1.0 if tv == 0 else 0.75
            el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="{sw}"/>'.format(
                x0=px0, x1=px1, y=yy, c=stroke, sw=sw
            ))

        n = len(years)
        step = panel_w / n
        bar_w = step * 0.74
        for j, yr in enumerate(years):
            bx = px0 + j * step + (step - bar_w) / 2.0
            row = counts[sym].get(yr, {})
            acc = 0
            for d, col in day_order:
                v = int(row.get(d + "_priced", 0))
                if v <= 0:
                    continue
                y_top = sy(acc + v)
                y_bot = sy(acc)
                el.append(
                    '  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                    'fill="{c}" stroke="#FFFFFF" stroke-width="0.5"/>'.format(
                        x=bx, y=y_top, w=bar_w, h=max(0.5, y_bot - y_top), c=col
                    )
                )
                acc += v

            # Uniform 4-year ticks starting at years[0]
            if (yr - years[0]) % 4 == 0:
                cx = bx + bar_w / 2.0
                el.append(txt(cx, bot_y + 15, str(yr), size=9.2, fill=MUTED, anchor="middle"))

        # Clear, self-explanatory annotation in open headroom above the 250 line pointing to 2010-2012 gap
        if sym == "2010.SR":
            cx_gap = px0 + 1.5 * step
            lbl_y = sy(273)
            el.append(txt(px0, lbl_y, "Saturdays absent before mid-2013", size=8.6, fill=OCHRE, weight="600"))
            el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.0"/>'.format(
                x=cx_gap, y1=lbl_y + 4, y2=sy(176), c=OCHRE
            ))
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.1" fill="{c}"/>'.format(
                x=cx_gap, y=sy(176), c=OCHRE
            ))

    return svg_wrap(W, H, el)


def build_fig2_mobile(data_dir):
    counts = load_weekday_counts(data_dir)
    W, H = 340, 642
    el = []

    # Compact 4-swatch key at top (2 rows for clean mobile readability)
    ky1, ky2 = 14, 31
    el.append('  <rect x="0" y="{y}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=NAVY))
    el.append(txt(16, ky1, "Sunday", size=11.5, fill=INK, weight="600"))
    el.append('  <rect x="76" y="{y}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=SLATE_DAYS[2]))
    el.append(txt(92, ky1, "Mon to Thu", size=11.5, fill=MUTED, weight="500"))
    el.append('  <rect x="176" y="{y}" width="11" height="9" rx="1" fill="{c}"/>'.format(y=ky1 - 8, c=CRIMSON))
    el.append(txt(192, ky1, "Friday", size=11.5, fill=CRIMSON, weight="600"))
    el.append('  <rect x="0" y="{y}" width="11" height="9" rx="1" fill="none" stroke="{c}" stroke-width="1.2" stroke-dasharray="2.5,1.5"/>'.format(y=ky2 - 8, c=OCHRE))
    el.append(txt(16, ky2, "Saturday (0 priced rows in all years)", size=11.2, fill=OCHRE, weight="600"))

    panels = [
        ("LUMI.TA", "Israel: Bank Leumi (LUMI.TA)", "No Sundays; Fridays start 2026", list(range(2008, 2027))),
        ("EMAAR.AE", "Dubai: Emaar (EMAAR.AE)", "Sundays end after 2021; no Fridays", list(range(2010, 2027))),
        ("2010.SR", "Saudi Arabia: SABIC (2010.SR)", "No Saturdays in any year", list(range(2010, 2027))),
    ]

    day_order = [("Sun", NAVY), ("Mon", SLATE_DAYS[0]), ("Tue", SLATE_DAYS[1]), ("Wed", SLATE_DAYS[2]), ("Thu", SLATE_DAYS[3]), ("Fri", CRIMSON)]
    y_ticks = [0, 100, 200]
    max_v = 290.0
    px0, px1 = 34.0, 336.0
    panel_w = px1 - px0
    panel_h = 122.0
    starts = [88.0, 286.0, 484.0]

    for (sym, title, note, years), top_y in zip(panels, starts):
        bot_y = top_y + panel_h
        el.append(txt(0, top_y - 26, title, size=12.5, fill=INK, weight="700"))
        el.append(txt(0, top_y - 10, note, size=11.2, fill=CRIMSON, weight="500"))

        def sy(v, ty=top_y, by=bot_y):
            return by - (v / max_v) * (by - ty)

        for tv in y_ticks:
            yy = sy(tv)
            stroke = AXIS if tv == 0 else GRID
            sw = 1.0 if tv == 0 else 0.75
            el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="{sw}"/>'.format(
                x0=px0, x1=px1, y=yy, c=stroke, sw=sw
            ))
            el.append(txt(26, yy + 4, str(tv), size=11.0, fill=MUTED, anchor="end"))

        n = len(years)
        step = panel_w / n
        bar_w = step * 0.74
        for j, yr in enumerate(years):
            bx = px0 + j * step + (step - bar_w) / 2.0
            row = counts[sym].get(yr, {})
            acc = 0
            for d, col in day_order:
                v = int(row.get(d + "_priced", 0))
                if v <= 0:
                    continue
                y_top = sy(acc + v)
                y_bot = sy(acc)
                el.append(
                    '  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                    'fill="{c}" stroke="#FFFFFF" stroke-width="0.5"/>'.format(
                        x=bx, y=y_top, w=bar_w, h=max(0.5, y_bot - y_top), c=col
                    )
                )
                acc += v
            if (yr - years[0]) % 4 == 0:
                el.append(txt(bx + bar_w / 2.0, bot_y + 17, str(yr), size=11.0, fill=MUTED, anchor="middle"))

        if sym == "2010.SR":
            cx_gap = px0 + 1.5 * step
            lbl_y = sy(274)
            el.append(txt(px0, lbl_y, "Saturdays absent before mid-2013", size=10.4, fill=OCHRE, weight="600"))
            el.append('  <line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.1"/>'.format(
                x=cx_gap, y1=lbl_y + 4, y2=sy(178), c=OCHRE
            ))
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{c}"/>'.format(
                x=cx_gap, y=sy(178), c=OCHRE
            ))

    return svg_wrap(W, H, el)


# =====================================================================
# CHART 3: Weekly vs Daily Volume Excess (Direct-labeled FT Line Chart)
# =====================================================================
def build_fig3_volume(data_dir, mobile=False):
    with open(os.path.join(data_dir, "daily_vs_weekly_volume_by_year.json"), encoding="utf-8") as f:
        vol = json.load(f)

    if not mobile:
        W, H = 680, 294
        x0, x1 = 36.0, 566.0
        y0, y1 = 28.0, 260.0
        ymin, ymax = -4.0, 31.0
        tick_years = [2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026]
        tick_size = 9.8
    else:
        W, H = 340, 326
        x0, x1 = 36.0, 326.0
        y0, y1 = 34.0, 268.0
        ymin, ymax = -4.0, 34.0
        tick_years = [2006, 2010, 2014, 2018, 2022, 2026]
        tick_size = 11.2

    def sx(yr_float):
        return x0 + ((yr_float - 2005.0) / (2026.0 - 2005.0)) * (x1 - x0)

    def sy(v):
        return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0)

    el = []

    # Horizontal gridlines
    for tv in [0, 10, 20, 30]:
        yy = sy(tv)
        is_zero = tv == 0
        el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="{sw}"/>'.format(
            x0=x0, x1=x1, y=yy, c="#7B808E" if is_zero else GRID, sw=1.1 if is_zero else 0.8
        ))
        lab = "+{}%".format(tv) if tv > 0 else "0%"
        el.append(txt(x0 - 7, yy + 3.5, lab, size=tick_size, fill=MUTED, anchor="end"))

    # Switch vertical markers
    switches = [
        (datetime.date(2013, 6, 29), "Saudi", "Jun 2013", OCHRE),
        (datetime.date(2022, 1, 3), "Dubai", "Jan 2022", CRIMSON),
        (datetime.date(2026, 1, 5), "Israel", "Jan 2026", NAVY),
    ]
    for d, mkt, dt_txt, col in switches:
        xv = d.year + (d.timetuple().tm_yday - 1) / 365.0
        px = sx(xv)
        el.append('  <line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{c}" stroke-width="0.9" stroke-dasharray="2.5,2.5" opacity="0.7"/>'.format(
            x=px, y0=y0, y1=y1, c=col
        ))
        if not mobile:
            ha = "start" if mkt == "Saudi" else "end"
            dx = 5 if mkt == "Saudi" else -5
            el.append(txt(px + dx, y0 + 11, "{} switch".format(mkt), size=9.2, fill=col, weight="600", anchor=ha))
            el.append(txt(px + dx, y0 + 22, dt_txt, size=8.8, fill=MUTED, anchor=ha))
        else:
            if mkt == "Saudi":
                el.append(txt(px + 4, y0 + 10, "Saudi", size=10.5, fill=col, weight="600"))
                el.append(txt(px + 4, y0 + 22, "Jun 13", size=10.0, fill=MUTED))
            elif mkt == "Dubai":
                el.append(txt(px - 4, y0 + 10, "Dubai", size=10.5, fill=col, weight="600", anchor="end"))
                el.append(txt(px - 4, y0 + 22, "Jan 22", size=10.0, fill=MUTED, anchor="end"))
            else:
                el.append(txt(px - 4, y0 - 14, "Israel Jan 26", size=10.5, fill=col, weight="600", anchor="end"))

    # Plot series: Kuwait baseline first, then Saudi, Israel, Dubai on top
    series = [
        ("NBK.KW", 2005, SLATE_LINE, 1.5, "4,3"),
        ("2010.SR", 2010, OCHRE, 2.1, ""),
        ("LUMI.TA", 2008, NAVY, 2.2, ""),
        ("EMAAR.AE", 2010, CRIMSON, 2.5, ""),
    ]

    for sym, y_start, col, sw, dash in series:
        ys = vol[sym]
        years = sorted(int(y) for y in ys if int(y) >= y_start)
        pts = [(sx(yr), sy(ys[str(yr)]["weekly_excess_pct"])) for yr in years]
        d_str = " ".join("{}{:.1f},{:.1f}".format("M" if i == 0 else "L", px, py) for i, (px, py) in enumerate(pts))
        dash_attr = ' stroke-dasharray="{}"'.format(dash) if dash else ""
        el.append('  <path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"{da}/>'.format(
            d=d_str, c=col, sw=sw, da=dash_attr
        ))
        # Subtle end/peak dots on the three primary series
        if sym != "NBK.KW":
            for px, py in pts:
                el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{c}" stroke="#FFFFFF" stroke-width="0.7"/>'.format(
                    x=px, y=py, c=col
                ))

    # Direct labels (zero detached legend box!)
    if not mobile:
        # Dubai (Emaar): right-margin direct label at 2026 endpoint (+20.37%)
        ey = sy(vol["EMAAR.AE"]["2026"]["weekly_excess_pct"])
        el.append(txt(x1 + 9, ey - 2, "Dubai (Emaar)", size=10.5, fill=CRIMSON, weight="700"))
        el.append(txt(x1 + 9, ey + 11, "+20.4% in 2026", size=9.4, fill=CRIMSON, weight="500"))

        # Israel (Bank Leumi): inline label along 2014-2019 plateau + endpoint
        ly = sy(vol["LUMI.TA"]["2016"]["weekly_excess_pct"])
        el.append(txt(sx(2016.2), ly - 15, "Israel (Bank Leumi)", size=10.2, fill=NAVY, weight="700", anchor="middle"))
        ly_end = sy(vol["LUMI.TA"]["2026"]["weekly_excess_pct"])
        el.append(txt(x1 + 9, ly_end - 2, "Israel (Leumi)", size=10.0, fill=NAVY, weight="600"))
        el.append(txt(x1 + 9, ly_end + 10, "+0.3% in 2026", size=9.2, fill=MUTED))

        # Saudi (SABIC): direct label beside 2011-2012 peak
        sy_pk = sy(vol["2010.SR"]["2011"]["weekly_excess_pct"])
        el.append(txt(sx(2010.6), sy_pk - 13, "Saudi Arabia (SABIC)", size=10.2, fill=OCHRE, weight="700", anchor="middle"))
        el.append(txt(sx(2010.6), sy_pk - 2, "+21.7% in 2011", size=9.0, fill=OCHRE, anchor="middle"))

        # Kuwait baseline: direct label above 2006-2008
        el.append(txt(sx(2005.2), sy(4.4), "Kuwait (NBK, baseline)", size=9.4, fill=FAINT, weight="500"))
    else:
        # Mobile: crisp direct inline labels + clean bottom 2-col key so nothing crowds
        el.append(txt(sx(2025.5), sy(25.8), "Emaar", size=11.2, fill=CRIMSON, weight="700", anchor="end"))
        el.append(txt(sx(2016.5), sy(13.2), "Bank Leumi", size=11.0, fill=NAVY, weight="700", anchor="middle"))
        el.append(txt(sx(2011.2), sy(23.8), "SABIC", size=11.0, fill=OCHRE, weight="700", anchor="middle"))
        # Clean bottom inline key row for full market names
        ky1, ky2 = 304, 321
        el.append('  <line x1="0" y1="{y}" x2="16" y2="{y}" stroke="{c}" stroke-width="2.5"/>'.format(y=ky1 - 4, c=CRIMSON))
        el.append(txt(22, ky1, "Dubai: Emaar", size=11.2, fill=INK, weight="600"))
        el.append('  <line x1="168" y1="{y}" x2="184" y2="{y}" stroke="{c}" stroke-width="2.3"/>'.format(y=ky1 - 4, c=NAVY))
        el.append(txt(190, ky1, "Israel: Bank Leumi", size=11.2, fill=INK, weight="600"))
        el.append('  <line x1="0" y1="{y}" x2="16" y2="{y}" stroke="{c}" stroke-width="2.2"/>'.format(y=ky2 - 4, c=OCHRE))
        el.append(txt(22, ky2, "Saudi: SABIC", size=11.2, fill=INK, weight="500"))
        el.append('  <line x1="168" y1="{y}" x2="184" y2="{y}" stroke="{c}" stroke-width="1.6" stroke-dasharray="4,2"/>'.format(y=ky2 - 4, c=SLATE_LINE))
        el.append(txt(190, ky2, "Kuwait: NBK", size=11.2, fill=MUTED, weight="500"))

    # X-axis ticks
    for yr in tick_years:
        px = sx(yr)
        el.append(txt(px, y1 + 17, str(yr), size=tick_size, fill=MUTED, anchor="middle"))

    return svg_wrap(W, H, el)


# =====================================================================
# CHART 4: October 2023 TA-125 Shock Week (FT/Bloomberg Unboxed Callout)
# =====================================================================
def build_fig4_october(data_dir, mobile=False):
    with open(os.path.join(data_dir, "october_2023_ta125.json"), encoding="utf-8") as f:
        oct_ = json.load(f)
    daily = oct_["daily_1d"]
    wk = [b for b in oct_["weekly_1wk_short_window"] if b["bar_start_local"].startswith("2023-10-01")][0]

    if not mobile:
        W, H = 680, 316
        x0, x1 = 48.0, 656.0
        y0, y1 = 22.0, 266.0
        ymin, ymax = 1690.0, 1925.0
        tick_size = 9.6
    else:
        W, H = 340, 314
        x0, x1 = 44.0, 326.0
        y0, y1 = 20.0, 238.0
        ymin, ymax = 1690.0, 1925.0
        tick_size = 11.0

    d_start = datetime.date(2023, 10, 2)
    d_end = datetime.date(2023, 10, 12)
    total_days = float((d_end - d_start).days)

    def sx(d_val):
        # d_val can be float days from Oct 2 or a datetime.date
        if isinstance(d_val, datetime.date):
            off = float((d_val - d_start).days)
        else:
            off = float(d_val)
        return x0 + (off / total_days) * (x1 - x0)

    def sy(v):
        return y1 - ((v - ymin) / (ymax - ymin)) * (y1 - y0)

    el = []

    # Subtle crimson blush column over Sunday Oct 8
    sun_x = sx(datetime.date(2023, 10, 8))
    band_l = sx(5.55)
    band_r = sx(6.45)
    el.append('  <rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>'.format(
        x=band_l, y=y0, w=band_r - band_l, h=y1 - y0, c=CRIMSON_TINT
    ))

    # Horizontal gridlines
    for tv in [1700, 1750, 1800, 1850, 1900]:
        yy = sy(tv)
        el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="0.8"/>'.format(
            x0=x0, x1=x1, y=yy, c=GRID
        ))
        el.append(txt(x0 - 8, yy + 3.5, "{:,}".format(tv), size=tick_size, fill=MUTED, anchor="end"))

    # Bottom hairline axis
    el.append('  <line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1"/>'.format(
        x0=x0, x1=x1, y=y1, c=AXIS
    ))

    # Split daily points into pre-gap (Oct 2-5) and post-gap (Oct 9-12)
    pre_pts = []
    post_pts = []
    for r in daily:
        if r["c"] is None:
            continue
        dt = datetime.date.fromisoformat(r["date"])
        pt = (dt, sx(dt), sy(r["c"]), r["c"])
        if dt <= datetime.date(2023, 10, 5):
            pre_pts.append(pt)
        else:
            post_pts.append(pt)

    # Subtle dotted gap connector between Thu Oct 5 and Mon Oct 9 (reads as skipped days, not a price path)
    thu_x, thu_y = pre_pts[-1][1], pre_pts[-1][2]
    mon_x, mon_y = post_pts[0][1], post_pts[0][2]
    el.append('  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.3" stroke-dasharray="2.5,3.5"/>'.format(
        x1=thu_x, y1=thu_y, x2=mon_x, y2=mon_y, c=SLATE_LINE
    ))

    # Solid navy line for pre and post
    for seg in (pre_pts, post_pts):
        d_str = " ".join("{}{:.1f},{:.1f}".format("M" if i == 0 else "L", p[1], p[2]) for i, p in enumerate(seg))
        el.append('  <path d="{d}" fill="none" stroke="{c}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>'.format(
            d=d_str, c=NAVY
        ))
        for _, px, py, _ in seg:
            el.append('  <circle cx="{x:.1f}" cy="{y:.1f}" r="4.0" fill="#FFFFFF" stroke="{c}" stroke-width="2.0"/>'.format(
                x=px, y=py, c=NAVY
            ))

    # Direct anchor value labels
    if not mobile:
        el.append(txt(pre_pts[0][1] + 7, pre_pts[0][2] - 6, "1,903", size=9.2, fill=NAVY, weight="600"))
        el.append(txt(thu_x + 4, thu_y - 10, "Thu close: 1,859", size=9.4, fill=NAVY, weight="600"))
        el.append(txt(mon_x + 7, mon_y + 16, "Mon: 1,747", size=9.2, fill=NAVY, weight="600"))
        el.append(txt((thu_x + mon_x) / 2.0 - 16, (thu_y + mon_y) / 2.0 + 18, "Daily series skips Sunday", size=9.0, fill=MUTED, anchor="end", style="italic"))
    else:
        el.append(txt(thu_x, thu_y - 10, "1,859", size=10.5, fill=NAVY, weight="600", anchor="middle"))
        el.append(txt(mon_x + 6, mon_y + 18, "1,747", size=10.5, fill=NAVY, weight="600"))
        el.append(txt((thu_x + mon_x) / 2.0 - 8, (thu_y + mon_y) / 2.0 + 18, "Skips Sunday", size=10.0, fill=MUTED, anchor="end", style="italic"))

    # Crimson diamond for Sunday Oct 8 weekly close (1,734.55)
    sun_y = sy(wk["c"])
    r_d = 6.2
    diamond = "M{x:.1f},{y1:.1f} L{x2:.1f},{y:.1f} L{x:.1f},{y2:.1f} L{x1:.1f},{y:.1f} Z".format(
        x=sun_x, y=sun_y, x1=sun_x - r_d, x2=sun_x + r_d, y1=sun_y - r_d, y2=sun_y + r_d
    )
    el.append('  <path d="{d}" fill="{c}" stroke="#FFFFFF" stroke-width="1.2"/>'.format(d=diamond, c=CRIMSON))

    # Clean UNBOXED FT-style direct annotation (price-only; volume detail lives in the caption)
    if not mobile:
        ax_tx = sx(6.75)
        ax_ty = sy(1882)
        el.append('  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.0"/>'.format(
            x1=sun_x + 4, y1=sun_y - 6, x2=ax_tx + 12, y2=ax_ty + 30, c=CRIMSON
        ))
        el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2.0"/>'.format(
            x1=ax_tx, x2=ax_tx + 24, y=ax_ty - 11, c=CRIMSON
        ))
        el.append(txt(ax_tx, ax_ty + 1, "Sunday, Oct 8: 1,734.55", size=10.6, fill=CRIMSON, weight="700"))
        el.append(txt(ax_tx, ax_ty + 14, "Short-window weekly bar close", size=9.4, fill=INK, weight="500"))
        el.append(txt(ax_tx, ax_ty + 26, "(no row in daily series)", size=9.2, fill=MUTED))
    else:
        ax_tx = sx(4.4)
        ax_ty = sy(1894)
        el.append('  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="1.0"/>'.format(
            x1=sun_x + 1, y1=sun_y - 7, x2=sx(6.15), y2=ax_ty + 34, c=CRIMSON
        ))
        el.append('  <line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2.0"/>'.format(
            x1=ax_tx, x2=ax_tx + 22, y=ax_ty - 12, c=CRIMSON
        ))
        el.append(txt(ax_tx, ax_ty + 1, "Sun, Oct 8: 1,734.55", size=11.5, fill=CRIMSON, weight="700"))
        el.append(txt(ax_tx, ax_ty + 15, "Short-window weekly close", size=10.6, fill=INK, weight="500"))
        el.append(txt(ax_tx, ax_ty + 28, "(no row in daily series)", size=10.3, fill=MUTED))

    # X-axis ticks
    if not mobile:
        for d_off in range(11):
            dt = d_start + datetime.timedelta(days=d_off)
            px = sx(dt)
            is_sun = dt.weekday() == 6
            col = CRIMSON if is_sun else MUTED
            wt = "700" if is_sun else "400"
            el.append(txt(px, y1 + 15, dt.strftime("%a"), size=9.2, fill=col, weight=wt, anchor="middle"))
            el.append(txt(px, y1 + 27, dt.strftime("%d %b"), size=9.0, fill=col, weight=wt, anchor="middle"))
            if dt.weekday() == 4:
                el.append(txt(px, y1 + 38, "(null)", size=8.4, fill=FAINT, anchor="middle"))
    else:
        for d_off in [0, 2, 4, 6, 8, 10]:
            dt = d_start + datetime.timedelta(days=d_off)
            px = sx(dt)
            is_sun = dt.weekday() == 6
            col = CRIMSON if is_sun else MUTED
            wt = "700" if is_sun else "400"
            wd_lbl = "Fri*" if dt.weekday() == 4 else dt.strftime("%a")
            el.append(txt(px, y1 + 17, wd_lbl, size=10.6, fill=col, weight=wt, anchor="middle"))
            el.append(txt(px, y1 + 31, dt.strftime("%-d Oct"), size=10.4, fill=col, weight=wt, anchor="middle"))
        el.append(txt(0, H - 10, "*Fri 6 Oct is listed as an empty (null) row in Yahoo daily data.", size=10.2, fill=MUTED))

    return svg_wrap(W, H, el)


def main():
    data_dir = find_data_dir()
    out_dir = HERE
    os.makedirs(out_dir, exist_ok=True)
    outputs = {
        "fig1_calendar_timeline.svg": build_fig1_desktop(),
        "fig2_weekday_rows.svg": build_fig2_desktop(data_dir),
        "fig2_weekday_rows_mobile.svg": build_fig2_mobile(data_dir),
        "fig3_weekly_volume.svg": build_fig3_volume(data_dir, mobile=False),
        "fig3_weekly_volume_mobile.svg": build_fig3_volume(data_dir, mobile=True),
        "fig4_october_2023.svg": build_fig4_october(data_dir, mobile=False),
        "fig4_october_2023_mobile.svg": build_fig4_october(data_dir, mobile=True),
    }
    for fn, content in outputs.items():
        assert "\u2014" not in content and "\u2013" not in content, f"Dash in {fn}"
        path = os.path.join(out_dir, fn)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Wrote {} ({:,} bytes)".format(fn, len(content)))


if __name__ == "__main__":
    main()
