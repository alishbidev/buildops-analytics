import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

SAMPLE = Path(__file__).parent / "fixtures" / "sample"


class SampleCopy:
    """A private copy of the sample that a test may change."""

    def __init__(self, folder: Path):
        self.folder = folder
        shutil.copytree(SAMPLE, folder)

    def change(self, name: str, edit) -> None:
        path = self.folder / f"{name}.csv"
        table = edit(pd.read_csv(path, dtype=str))
        table.to_csv(path, index=False, lineterminator="\n")
        manifest_path = self.folder / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["tables"][name] = {"rows": len(table), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    def keep_reports(self, *reports: str) -> None:
        for name in ("project_reports", "budget_by_year", "schedule_history"):
            self.change(name, lambda t: t[t.reporting_period.isin(reports)])
        self.change("budget_history", lambda t: t[t.year_month_reported <= max(reports)])


@pytest.fixture
def sample(tmp_path) -> SampleCopy:
    return SampleCopy(tmp_path / "2026-12-24")


@pytest.fixture(autouse=True)
def own_dbt_folders(tmp_path, monkeypatch):
    """Keep dbt's work files apart, so test files can run at the same time."""
    monkeypatch.setenv("DBT_TARGET_PATH", str(tmp_path / "target"))
    monkeypatch.setenv("DBT_LOG_PATH", str(tmp_path / "logs"))
