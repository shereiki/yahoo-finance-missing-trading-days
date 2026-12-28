# Yahoo Finance's daily history drops one trading day a week in Dubai, Israel and Saudi Arabia

**Author:** Sameer Hereiki
**Report date:** December 27, 2026
**Report page:** [https://aunit.ai/research/yahoo-finance-missing-trading-days](https://aunit.ai/research/yahoo-finance-missing-trading-days)
**Repository:** [https://github.com/shereiki/yahoo-finance-missing-trading-days](https://github.com/shereiki/yahoo-finance-missing-trading-days)
**Contact:** [sameer@aunit.ai](mailto:sameer@aunit.ai)

## Why this is a major problem

Yahoo Finance's daily history drops roughly one trading day out of every five across years of data in Dubai, Israel and Saudi Arabia, and gives users no warning. In Dubai alone, the 4,765 missing Friday sessions across 56 actively traded stocks in 2025 and 2026 accounted for 73.6 billion AED (about $20 billion, or 19.3% of traded value), and the gaps are still happening every week nearly five years after the exchange switched its trading days. Because Yahoo Finance data feeds spreadsheets, Python tools such as `yfinance`, and AI assistants, the missing sessions silently inflate measured volatility (median +9.2%, and +15% to +20% on large Dubai stocks), distort liquidity and Monday returns (+12.5% average move), and erase event-day prices such as October 8, 2023 on Israel's TA-125.

## Summary of the finding

- **Dubai (DFM):** Moved from Sunday-Thursday to Monday-Friday on January 3, 2022. Yahoo's daily history still uses Sunday-Thursday, omitting every Friday session since January 2022 (only the single most recent Friday appears temporarily) and listing 5,505 empty Sunday rows in 2025-2026 on days when Dubai is closed. Across 56 actively traded Dubai stocks from January 2025 to December 10, 2026, **4,765 of 4,765 Friday sessions** are missing (19.5% of sessions and 19.3% of traded value, 73.6 billion AED out of 381.3 billion AED).
- **Israel (TASE):** Moved from Sunday-Thursday to Monday-Friday on January 5, 2026. Yahoo's daily history applies Monday-Friday across all years, leaving zero Sunday prices before 2026 for Bank Leumi (`LUMI.TA`), Teva (`TEVA.TA`), and the TA-125 index (`^TA125.TA`), including Sunday, October 8, 2023 (the first trading day after the October 7 attacks).
- **Saudi Arabia (Tadawul):** Moved from Saturday-Wednesday to Sunday-Thursday on June 29, 2013. Yahoo's daily history applies Sunday-Thursday across all years, leaving zero Saturday prices before mid-2013 for SABIC (`2010.SR`) and Al Rajhi Bank (`1120.SR`).

Some of Yahoo's weekly (`1wk`) downloads still show the missing sessions, although what the weekly bars contain depends on the requested date range. Based on the full-history download from 2000 to December 2026, comparing Yahoo's weekly volume with the sum of its daily volumes by year shows gaps of 20% to 24% for Emaar from 2022 to 2026, 7% to 18% for Bank Leumi from 2008 to 2025, and 21% to 22% for SABIC in 2011 and 2012, while matching within roughly 1% during years when Yahoo's daily calendar matches the exchange (and staying close across the full span for Kuwait's `NBK.KW`, shown as a comparison baseline in Figure 3). For the TA-125 week of October 2 to 8, 2023, a short-window weekly download around that month returns a weekly bar closing at 1,734.55 (the Sunday close) with 211,618,600 shares, compared with 138,107,800 shares across the Monday-to-Thursday daily rows (a difference of 73,510,800 shares). A weekly download of the TA-125's full history from 2000 does not show that Sunday close for the same week, so this check depends on the shorter request.

All checks were confirmed again on December 27, 2026, and the gaps remained present. We cannot see Yahoo's systems, so the fixed-weekday filter explanation is an inference from the data, not a confirmed cause. Nothing we found suggests the gaps are deliberate.

## Key figures

### Figure 1: Trading-week calendar alignment (2005 to 2026)

![Trading-week calendar alignment across Israel, Dubai and Saudi Arabia](figures/fig1_calendar_timeline.png)

*In each market, Yahoo's daily series applies a single five-day calendar across all years, dropping every session on the weekday outside that fixed set.*

### Dubai top 10 stocks: Official DFM vs. Yahoo Finance annualized volatility (2025-2026)

![Dubai top 10 stocks annualized volatility comparison](figures/fig5_dubai_volatility.png)

*Annualized standard deviation of daily log returns, Jan 2025 to Dec 10, 2026. Median difference across all 56 actively traded stocks: +9.2% (77% higher on Yahoo).*

### Figure 2: Weekday presence of priced Yahoo daily rows by year (2008 to 2026)

![Weekday presence of priced daily rows by year](figures/fig2_weekday_rows.png)

*Each tile shows whether Yahoo Finance daily (1d) data contains priced sessions for that weekday and year. Crimson tiles mark scheduled exchange trading days where Yahoo returns 0 priced rows (Dubai 2026 includes 1 row for the single most recent Friday, Dec 25).*

### Figure 3: Weekly vs. daily volume excess by year across four markets (2008 to 2026)

![Weekly vs daily volume excess by year across four markets](figures/fig3_weekly_volume.png)

*Annual percentage by which Yahoo weekly (1wk) volume exceeds the sum of daily (1d) volumes on a shared vertical scale (full-history 2000 to Dec 27, 2026 download). Saudi Arabia's 2013 bar (+6.8%) spans its June 29, 2013 switch; 2026 is a partial year through December 27 (Israel switched January 5, 2026). Kuwait (NBK.KW) serves as the aligned comparison baseline.*

### Figure 4: TA-125 daily closes around Sunday, October 8, 2023

![TA-125 around Sunday October 8, 2023](figures/fig4_october_2023.png)

*Yahoo's daily series omits Sunday, October 8 entirely (while listing Friday, October 6 as an empty null row). The crimson diamond marks the 1,734.55 Sunday close preserved in Yahoo's short-window weekly bar covering October 2 to 8 (which also includes 73,510,800 Sunday shares absent from the daily rows).*

## What this means for users

The gaps pass silently into spreadsheets, Python libraries such as `yfinance`, and AI assistants. Because Yahoo's weekly downloads show missing sessions only for certain requested date ranges, weekly data is not a reliable substitute without checking.

## Repository contents

- `report/yahoo-finance-missing-trading-days.pdf`: the 5-page editorial report.
- `scripts/`: Python 3.8+ standard-library scripts to download fresh Yahoo Finance chart data and reproduce every check.
- `data/`: derived summary CSV and JSON files behind all numbers and figures (no raw Yahoo or exchange data; see `data/README.md`).
- `figures/`: publication-grade desktop and mobile SVG and 3x PNG figures matching the report (`fig1_calendar_timeline`, `fig2_weekday_rows`, `fig3_weekly_volume`, `fig4_october_2023`, `fig5_dubai_volatility`) plus `build_charts.py` (standard library only).

## How to reproduce

All verification scripts and the SVG chart builder use the Python 3.8+ standard library with no third-party dependencies.

1. Download fresh daily (`1d`) and weekly (`1wk`) Yahoo Finance chart JSON files (full history from 2000 to December 2026, plus the short October 2023 weekly window for `^TA125.TA`) into the gitignored `data/raw/` directory:

```bash
python3 scripts/fetch_yahoo.py
```

2. Count daily rows by weekday and year:

```bash
python3 scripts/check_weekdays.py
```

3. Compare yearly weekly bar volume against the sum of daily volumes (using the full-history 2000 to December 2026 downloads):

```bash
python3 scripts/check_weekly_volume.py
```

4. Check the TA-125 October 2023 week (daily rows vs. the short-window weekly bar around October 2023):

```bash
python3 scripts/check_october_2023.py
```

5. Optional: verify the 56-stock Dubai comparison against a local copy of official DFM daily records (see the section below for source and expected JSON format):

```bash
python3 scripts/check_dubai_dfm.py --official /path/to/dfm_daily_official.json --fetch-yahoo
```

6. Regenerate all custom SVG charts from `data/`:

```bash
python3 figures/build_charts.py
```

## Official Dubai Financial Market records

Official Dubai daily prices are published by the Dubai Financial Market on its historical company prices page:

- [https://www.dfm.ae/the-exchange/statistics-reports/historical-data/company-prices](https://www.dfm.ae/the-exchange/statistics-reports/historical-data/company-prices)

That page lists daily prices for all listed companies one trading day at a time and covers about the last two years. Because those records are exchange data, they are not redistributed in this repository.

To run `scripts/check_dubai_dfm.py` against your own local copy of the official DFM daily records, format the file as a JSON object keyed by date `"YYYY-MM-DD"`, where each value is a list of stock rows in which:

- index `0` is the symbol (string, e.g. `"EMAAR"`)
- index `2` is the closing price (number)
- index `6` is the traded volume (integer)
- index `7` is the traded value in AED (number)

## Data notes

Because Yahoo Finance's terms restrict redistribution of its raw downloads and Dubai Financial Market daily records are exchange data, raw files are excluded from this repository. The `data/` folder contains derived aggregate summaries only, and `data/raw/` is gitignored. See `data/README.md` for details.

## Earlier reports and credit

Parts of this issue were documented independently prior to this report:

- **Samir Orujov (ADA University), October 2026:** Working paper *"Calendar time, foreign trading and the weekend: evidence from three changes of the trading week"* ([github.com/sorujov/trading-week-switches](https://github.com/sorujov/trading-week-switches)), Appendix E ("Missing sessions in free daily data"), which documented missing pre-2026 Sunday rows in Yahoo's daily TA-125 data and missing post-2021 Friday rows for Emaar in Dubai.
- **QuantLib fork issue #218 (November 10, 2026):** [github.com/dudleylane/QuantLib/issues/218](https://github.com/dudleylane/QuantLib/issues/218), noting that Yahoo's `^TA125.TA` daily rows run Monday to Friday with no Sundays.
- **yfinance issue #1936 (May 16, 2024):** [github.com/ranaroussi/yfinance/issues/1936](https://github.com/ranaroussi/yfinance/issues/1936), reporting missing Sunday sessions for Kuwait's NBK on Yahoo Finance.

This report adds the 56-stock comparison against official Dubai Financial Market records, the comparison with Yahoo's weekly history, the Saudi Saturday sessions, and verification as of December 27, 2026.

## License

Code in this repository is licensed under the MIT License (see `LICENSE`). Report text and derived summary tables are by Sameer Hereiki.
