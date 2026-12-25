# Data report

**Audience:** anyone who wants to use or question the numbers.

All figures are from the copy of 24 December 2026: 11 reports, from May 2023 to September 2026.

## What the city publishes

| Table | Rows | One row is |
| --- | --- | --- |
| `project_reports` | 62,354 | a project and one of its schedules, in one report |
| `budget_by_year` | 319,830 | a project's budget for one fiscal year, in one report |
| `schedule_history` | 24,822 | a schedule's completion date in one report |
| `budget_history` | 56,862 | a project's budget in one month, since 2006 |

A **project** is a budget with a number. A **schedule** is a piece of work with dates. One project can have several schedules, and 331 schedules serve several projects.

## Results

### Cost growth

| | Projects compared | Grew more than 10% |
| --- | --- | --- |
| All projects | 7,543 | 1,933 (26%) |
| Still in the latest report | 5,276 | 1,665 (32%) |
| No longer in the reports | 2,267 | 268 (12%) |

Compared are the first and last budget of each project that is in at least two reports and started above zero. Projects still listed went from $134.4 billion to $155.9 billion.

### Delays

| | Schedules compared | More than 30 days later | Middle delay |
| --- | --- | --- | --- |
| All schedules | 2,321 | 1,503 (65%) | 471 days |
| Finished | 841 | 398 (47%) | 274 days |
| Not finished | 1,480 | 1,105 (75%) | 600 days |

367 schedules moved more than 30 days earlier. The middle delay is the median of the delayed ones.

A completion date moved more than 30 days later 4,234 times between two reports. The city gives a reason for 2,558 of them. The most common are a changed scope or design (786), permits (531) and budget limits (428).

## Traps, and what the project does

| Trap | What happens here |
| --- | --- |
| A project's budget is repeated for each schedule. Adding up the latest report gives $208.1 billion instead of $160.2 billion. | Each budget counts once per report. A test compares it with the yearly budgets, which are published separately. |
| `budget_history` holds 5,648 of the 5,648 projects in the latest report, but only 299 of the 3,201 that have left. Growth measured on it alone would be about survivors. | Growth is measured on the reports, which hold every project. |
| `budget_history` repeats 268 project months, 81 of them with two different budgets. | The report of that month decides. In all 81 cases it matches exactly one of the two. |
| One completion date is in the year 3026. | It is emptied and flagged, not guessed. |
| Phases are written in several ways, such as "(On-hold)" and "(On Hold)". | They get one spelling and nine groups. |
| Two agencies can use the same project number for their own part. | The key is agency and number together. |

## Limits

- **"First" means first published here.** A project may have been late or over its budget before May 2023.
- **Growth isn't overspending.** The data doesn't say whether work was added.
- **Many projects have no schedule.** 46% of the rows in `project_reports` have none. The city shows one from the design phase on.
- **A schedule leaves `schedule_history` once it is finished.** Its last date is the completion date.
- **8 schedules are missing from `schedule_history`** although projects refer to them. A test warns if there are more.
- **Agencies are hard to compare.** Nine of the 25 have no more than 20 current projects, and twelve have no schedules to compare.
- **There are no invoices or contractors** in these tables.

## How the results were checked

The main results were calculated a second time with pandas, straight from the published files and without any dbt code. All nine agree: [the calculation](../tests/independent.py). The number of days between two dates also agrees with the city's own figure for every change.
