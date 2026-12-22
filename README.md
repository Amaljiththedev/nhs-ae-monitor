# NHS A&E Monitor

[![tests](https://github.com/Amaljiththedev/nhs-ae-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Amaljiththedev/nhs-ae-monitor/actions/workflows/tests.yml)

How long do people wait in A&E in the North West, and is it getting better or worse?

This project loads 24 months of NHS England data into PostgreSQL, checks it, works out the key figures in SQL and shows them in a three-page Power BI report.

![Overview page](docs/screenshots/1_overview.jpg)

## What it found

In November 2026, Liverpool University Hospitals dealt with **48.2%** of major A&E patients inside 4 hours, down from 52.1% a year earlier. The North West as a whole stayed at about 57.8%.

Read the one-page version: [November 2026 briefing](reports/briefing_2026_11.md).

## How it works

```
24 monthly CSV files  ->  Python checks  ->  PostgreSQL  ->  SQL views  ->  Power BI
```

| Part | What it does |
|---|---|
| `src/read_file.py` | Reads one NHS file, tidies it and separates the TOTAL row |
| `src/checks.py` | Five data checks |
| `src/load.py` | Loads every month and records the check results |
| `sql/01_tables.sql` | Tables, with a note on what each column means |
| `sql/02_views.sql` | 4-hour performance, monthly change, 12-month rolling figure, ranking |
| `src/export_report_data.py` | Saves the results for Power BI |
| `powerbi/` | The report, saved as a Power BI project |
| `tests/` | 14 tests covering the reading, the checks and the SQL, run on GitHub after every push |

## Can the numbers be trusted?

- Every file is checked for negative numbers, missing names, repeated providers and more long waits than patients.
- All providers are added up and compared with the NHS's own TOTAL row, column by column. All 24 months match.
- The England figures for November 2026 match NHS England's [published commentary](https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/12/Statistical-commentary-November-2026-SQ21fr.pdf). A test checks this.
- The Power BI figures were compared with the SQL for all 18 trusts in all 24 months, with no differences.

## Problems in the data, and what I did

- **Hidden spaces.** Some older files had a space after the region name, which split the North West into two regions. Text is now cleaned on loading.
- **Trusts that changed name.** Two did during the period. Trusts are matched on their code, and the latest name is shown.
- **Booked appointments.** NHS England reports them in separate columns but includes them in its headline figures. Leaving them out gave 47.9% for Liverpool instead of 48.2%.

## A choice I made

Each month is deleted and reloaded as a whole, in one transaction, instead of updating single rows. It does a little more work, but a revised NHS file fully replaces the old one, and running the loader twice never creates duplicates.

## Limits

- The data shows what happened, not why.
- Figures are for whole trusts, not individual hospitals.
- Alder Hey only treats children, so its first place in the ranking is not a like-for-like comparison.
- New monthly files are downloaded by hand.

## Run it yourself

You need Python 3, PostgreSQL and, for the report, Power BI Desktop on Windows.

```
git clone https://github.com/Amaljiththedev/nhs-ae-monitor.git
cd nhs-ae-monitor
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your PostgreSQL details. Then:

```
python src/create_db.py
python src/load.py
python src/create_views.py
python src/export_report_data.py
python -m pytest
```

Open `powerbi/NHS_AE_Monitor.pbip`. Under **Transform data > Edit parameters**, set `DataFolder` to the full path of your `data/report` folder, then refresh.

`start_db.ps1` only starts the separate database on my own laptop. You do not need it.

## More screenshots

![Trend page](docs/screenshots/2_trend.jpg)

![Data checks page](docs/screenshots/3_data_checks.jpg)

## Credits

Data: NHS England, [A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/).

Built with help from an AI coding assistant (Claude Code).
