# NHS A&E Monitor

[![tests](https://github.com/Amaljiththedev/nhs-ae-monitor/actions/workflows/tests.yml/badge.svg)](https://github.com/Amaljiththedev/nhs-ae-monitor/actions/workflows/tests.yml)

How long do people wait in A&E in the North West, and is it getting better or worse?

This project loads 24 months of NHS England data into PostgreSQL, checks it, works out the key figures in SQL and shows them in a three-page Power BI report.

![Overview page](docs/screenshots/1_overview.jpg)

## What it found

In November 2026, Liverpool University Hospitals dealt with **48.2%** of major A&E patients inside 4 hours, down from 52.1% a year earlier. The North West as a whole stayed at about 57.8%.

Read the one-page version: [November 2026 briefing](reports/briefing_2026_11.md). There is also a [version written by AI](reports/ai_briefing_2026_11.md), with every number checked by code.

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
| `src/briefing_facts.py` | Works out the facts for the AI briefing |
| `src/write_briefing.py` | Asks the AI to write it |
| `src/number_checker.py` | Checks every sentence before it is saved |
| `powerbi/` | The report, saved as a Power BI project |
| `tests/` | 43 tests covering the reading, the checks, the SQL and the AI briefing, run on GitHub after every push |

## The AI briefing, and why its numbers can be trusted

A small AI model running on my own laptop writes a short monthly briefing. It is never trusted with the numbers.

1. **SQL works out the facts**, such as "Liverpool, within 4 hours: 52.1% to 48.2%".
2. **The AI chooses five facts** and writes one sentence about each.
3. **Fixed rules check every sentence**: the numbers, dates, place, direction and measure must match the fact. Reasons are blocked, because the data does not say why anything happened.
4. **If anything fails, the problems go back to the AI.** After three failed tries, nothing is saved.

I tested the checker on 12 months of real facts. It accepted all 108 true sentences and blocked all 1,328 that I had altered, for example by changing a digit or swapping the place.

What it cannot do: the rules are strict, so the writing is plain, and they do not judge whether the AI picked the most useful facts. A person should still read it before it is sent.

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

For the AI briefing, install [Ollama](https://ollama.com), then run the lines below. It needs about 6 GB of free memory and took about two minutes on my laptop.

```
ollama pull qwen3:8b
python src/write_briefing.py 2026-11
```

`start_db.ps1` only starts the separate database on my own laptop. You do not need it.

## More screenshots

![Trend page](docs/screenshots/2_trend.jpg)

![Data checks page](docs/screenshots/3_data_checks.jpg)

## Credits

Data: NHS England, [A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/).

Built with help from an AI coding assistant (Claude Code).
