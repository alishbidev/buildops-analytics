# BuildOps Analytics

[![Tests](https://github.com/alishbidev/buildops-analytics/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alishbidev/buildops-analytics/actions/workflows/ci.yml)

Which New York City construction projects grew in cost, and which finish late? A dbt project on the city's own published budgets and schedules, with every number traceable to the published file.

![26% of 7,543 projects grew by more than 10%. 551 more than doubled.](docs/images/cost-growth.svg)

![65% of 2,321 schedules moved more than 30 days later. 486 moved by more than two years.](docs/images/delays.svg)

## What the data shows

On the copy of 24 December 2026, with reports since May 2023:

- **26% of projects grew by more than 10%.** That is 1,933 of 7,543. 551 of them more than doubled.
- **65% of schedules moved more than 30 days later.** That is 1,503 of 2,321, half of them by 471 days or more.
- **The current budgets add up to $160 billion, not $208 billion.** The city repeats a project's budget for each of its schedules, so adding up the published column gives $48 billion too much.

Growth is not the same as overspending: the city may have added work. The [data report](docs/DATA_REPORT.md) explains each number and its limits.

## How it works

```mermaid
flowchart LR
    city["City tables<br/>new report 3 times a year"] --> copy["Checked copy<br/>on disk"]
    copy --> raw[("Raw<br/>as published")]
    raw --> staging["Staging<br/>types and names"]
    staging --> int["Intermediate<br/>each budget once"]
    int --> marts["Marts<br/>projects, growth, delays"]
    int --> snap["Snapshot<br/>history of schedules"]
```

Python downloads and loads the data. dbt does everything after that, on DuckDB, a free database in one file.

**Built with:** Python, SQL, dbt, DuckDB, pytest and GitHub Actions.

![The tables and tests, and how they depend on each other](docs/images/tables.png)

<sup>Drawn by dbt from the code. Green tables are the loaded data. Click the picture to enlarge it.</sup>

## Worth a look

| What | How | Code |
| --- | --- | --- |
| Loading only what is new | A report is rebuilt only if it is new or the city corrected it | [int_project_reports.sql](dbt/models/intermediate/int_project_reports.sql) |
| Keeping history | A dbt snapshot stores every version of each schedule, and a test compares it with the city's own history | [snap_schedules.sql](dbt/snapshots/snap_schedules.sql), [the test](dbt/tests/snapshot_matches_published_history.sql) |
| Not counting money twice | Each budget counts once, and must match the yearly budgets the city publishes separately | [budget_matches_yearly_budgets.sql](dbt/tests/budget_matches_yearly_budgets.sql) |
| Recovering from a failure | A build that stops halfway can be run again without damaging the history | [test_run.py](tests/test_run.py) |
| Checking the results | The main results were calculated again with pandas, without any dbt code, and agree | [independent.py](tests/independent.py) |

The [design](docs/DESIGN.md) explains the choices.

## Run it

It needs no account, about 60 MB for the data and 650 MB for the Python packages. Python must be 3.11 to 3.14, because dbt does not support 3.15 yet. If you have another of these versions, change `3.13` in the first line.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m buildops download
.venv\Scripts\python -m buildops run
```

The first run loads all 11 reports one after another and takes one to two minutes. Later runs load only what is new or corrected.

| Command, after `.venv\Scripts\python -m` | What it does |
| --- | --- |
| `buildops check` | Proves that the saved copy is complete and unchanged |
| `buildops dbt docs generate`, then `buildops dbt docs serve` | Opens the documentation and the picture of how tables depend on each other |
| `pytest` | Runs the automated tests on a small sample of real rows |

After a new report, `.venv\Scripts\python tools/make_charts.py` draws the charts again.

**Status:** runs on one computer. Snowflake is the next stage and has not been run yet.

**Source:** [Capital Projects Dashboard](https://data.cityofnewyork.us/browse?Data-Collection_Data-Collection=Capital+Projects+Dashboard), NYC Open Data. This project is not connected to the City of New York.
