# Design

**Audience:** someone who wants to change this project or judge how it is built.

## The steps

1. **Download.** Saves all four tables under `data/raw/<day>`. A copy counts only if its rows match the city's count and nothing changed meanwhile. A finished copy is never overwritten.
2. **Load.** Copies the rows into the `raw` tables as text, with the file name, row number and load time. Nothing is cleaned here, so every result can be traced back.
3. **dbt.** Builds and tests everything else.

| Layer | Tables | Job |
| --- | --- | --- |
| `staging` | `stg_*` | Types, names, spelling |
| `intermediate` | `int_*` | One row per project and report, one row per schedule and report |
| `snapshots` | `snap_schedules` | Every version of every schedule, with valid dates |
| `marts` | `dim_*`, `project_schedules`, `fct_*`, `agg_agencies` | Tables for answering questions |

## Choices

**One report at a time.** The city publishes all reports in one file. Loading them in order means new data is added to what is there, and the snapshot records real changes, as it would have since 2023.

**Whole reports are replaced.** The loader keeps a fingerprint per report and table. An unchanged report is skipped. A new or corrected one is replaced completely, both in `raw` and in the incremental tables, so no old rows stay behind.

**Corrections change results, not history.** If the city corrects an old report, the marts follow. The snapshot keeps what was published at the time.

**A stopped build can be repeated.** A report is marked as built only when dbt has finished. If it stops, the next run takes back that report's history and builds it again.

**The snapshot is checked against the city.** The city publishes its own schedule history. A test compares the two for every report, except those corrected later.

**Tests that warn and tests that stop.** Wrong totals, repeated keys and broken links stop the build. A new spelling of a phase or a new delay reason only warns, because the numbers stay right.

## Prepared for Snowflake

Date differences go through dbt's own macro, and login details come from environment variables. The SQL has not been run on Snowflake yet, so some of it may need changes.
