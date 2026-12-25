"""Cut a small sample of real projects out of a saved copy, for the tests. Usage: make_sample.py COPY TARGET"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

source, target = Path(sys.argv[1]), Path(sys.argv[2])
tables = {name: pd.read_csv(source / f"{name}.csv", dtype=str)
          for name in ("project_reports", "budget_by_year", "schedule_history", "budget_history")}
main, dates, history = tables["project_reports"], tables["schedule_history"], tables["budget_history"]
for table in (main, tables["budget_by_year"], history):
    table["key"] = table.managing_agency + "-" + table.fms_id

latest = main.reporting_period.max()
rows = main.groupby(["reporting_period", "key"]).size()
several = rows[rows.between(2, 4)].reset_index().key.drop_duplicates().head(12)         # budgets repeated per schedule
repeats = history[history.duplicated(["key", "year_month_reported"], keep=False)].key.drop_duplicates().head(8)
gone = main.groupby("key").reporting_period.max().loc[lambda last: last < latest].index[::300][:10]
odd_dates = main[main.pid.eq("3461") & main.managing_agency.eq("FDNY")].key.drop_duplicates()    # the year 3026
between = history[history.year_month_reported.eq("202602")].key.head(1)                 # a budget between two reports
others = pd.Series(main.key.unique()).sample(40, random_state=7)
keys = set(several) | set(repeats) | set(gone) | set(odd_dates) | set(between) | set(others)

part = main[main.key.isin(keys)]
schedules = set(zip(part.managing_agency, part.pid, strict=True))
in_part = [pair in schedules for pair in zip(dates.managing_agency, dates.pid, strict=True)]
sample = {"project_reports": part, "schedule_history": dates[in_part],
          "budget_by_year": tables["budget_by_year"].query("key in @keys"),
          "budget_history": history.query("key in @keys")}
target.mkdir(parents=True, exist_ok=True)
manifest = {"day": source.name, "source": "sample of real rows", "tables": {}}
for name, table in sample.items():
    path = target / f"{name}.csv"
    table.drop(columns="key", errors="ignore").to_csv(path, index=False, lineterminator="\n")
    manifest["tables"][name] = {"rows": len(table), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
(target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
print({name: len(table) for name, table in sample.items()}, len(keys), "projects")
