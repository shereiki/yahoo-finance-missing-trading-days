# Derived Data Notes

This directory contains only derived summary tables and aggregate statistics used in the report and figures.

## What is omitted and why

- **Raw Yahoo Finance JSON responses (`data/raw/`)** are not included in this repository because Yahoo Finance's terms of service limit redistribution of its raw market data. The `data/raw/` path is listed in `.gitignore`.
- **Official Dubai Financial Market (DFM) daily records** are exchange data and are not redistributed here. See the "Official Dubai Financial Market records" section in the root `README.md` for the official DFM historical company prices page (`https://www.dfm.ae/the-exchange/statistics-reports/historical-data/company-prices`) and the JSON schema expected by `scripts/check_dubai_dfm.py`.

## Included derived files

- `weekday_counts_by_year.csv` and `weekday_composition_by_year.json`: counts of total and priced Yahoo daily rows by weekday and year across the checked Dubai, Israel, Saudi Arabia, and Kuwait symbols.
- `daily_vs_weekly_volume_by_year.csv` and `daily_vs_weekly_volume_by_year.json`: annual sum of Yahoo daily volumes compared with the annual sum of Yahoo weekly bar volumes from the full-history (2000 to December 2026) downloads.
- `october_2023_ta125.json`: daily rows and short-window weekly bars around October 2023 for `^TA125.TA`, documenting the missing Sunday, October 8 session.
- `dubai_volatility_by_stock.csv`: annualized daily return volatility and Monday mean absolute return across 56 actively traded DFM stocks (January 2025 to December 10, 2026), comparing official DFM records with Yahoo Finance daily data.
- `dubai_top10_volatility.csv`: compact subset of `dubai_volatility_by_stock.csv` for the ten large Dubai names shown in the report table.
- `dubai_summary.json`: aggregate Dubai volatility and Monday return statistics across all 56 stocks.

## How to regenerate

Run the scripts in `../scripts/` from the repository root using Python 3.8+ (standard library only):

```bash
python3 scripts/fetch_yahoo.py
python3 scripts/check_weekdays.py --write
python3 scripts/check_weekly_volume.py --write
python3 scripts/check_october_2023.py --write
```

To reproduce the Dubai comparison against official DFM records, supply your own local copy of the DFM daily records JSON (see root `README.md` for format):

```bash
python3 scripts/check_dubai_dfm.py --official /path/to/dfm_daily_official.json --fetch-yahoo
```
