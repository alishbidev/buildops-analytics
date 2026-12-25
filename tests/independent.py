"""The main results, worked out again with pandas straight from the published files, without any dbt code."""
from pathlib import Path

import pandas as pd


def expected(folder: Path) -> dict:
    def read(name):
        return pd.read_csv(folder / f"{name}.csv", dtype=str)

    main, dates = read("project_reports"), read("schedule_history")
    main["budget"] = main.total_budget.astype(float)
    main["key"] = main.managing_agency + "-" + main.fms_id
    once = main.drop_duplicates(["reporting_period", "key"]).sort_values("reporting_period")
    latest = once.reporting_period.max()
    ends = once.groupby("key").agg(first=("budget", "first"), last=("budget", "last"), n=("budget", "size"))
    ends = ends[(ends.n > 1) & (ends["first"] > 0)]

    dates["key"] = dates.managing_agency + "-" + dates.pid
    dates = dates[dates.completion_date.notna()]
    dates = dates[dates.completion_date.str[:4].astype(int).between(1990, 2100)].sort_values("reporting_period")
    dates["day"] = pd.to_datetime(dates.completion_date.str[:10])
    spans = dates.groupby("key").agg(first=("day", "first"), last=("day", "last"), n=("day", "size"))
    moved = (spans["last"] - spans["first"]).dt.days[spans.n > 1]
    return {
        "projects": once.key.nunique(),
        "projects_now": int((once.reporting_period == latest).sum()),
        "budget_now": once.loc[once.reporting_period == latest, "budget"].sum(),
        "budget_if_added_up_wrongly": main.loc[main.reporting_period == latest, "budget"].sum(),
        "projects_compared": len(ends),
        "projects_grew": int((ends["last"] > ends["first"] * 1.1).sum()),
        "schedules_compared": len(moved),
        "schedules_delayed": int((moved > 30).sum()),
        "median_delay": float(moved[moved > 30].median()),
    }


QUERIES = {
    "projects": "select count(*) from marts.dim_projects",
    "projects_now": "select count(*) from marts.dim_projects where in_latest_report",
    "budget_now": "select sum(current_budget) from marts.agg_agencies",
    "budget_if_added_up_wrongly": "select sum(total_budget) from staging.stg_project_reports "
                                  "where report_id = (select max(report_id) from staging.stg_project_reports)",
    "projects_compared": "select sum(projects_compared) from marts.agg_agencies",
    "projects_grew": "select sum(projects_grew) from marts.agg_agencies",
    "schedules_compared": "select sum(schedules_compared) from marts.agg_agencies",
    "schedules_delayed": "select sum(schedules_delayed) from marts.agg_agencies",
    "median_delay": "select median(days_moved) from marts.fct_schedule_delays where is_delayed",
}


def built(db) -> dict:
    return {name: float(db.execute(query).fetchone()[0]) for name, query in QUERIES.items()}
