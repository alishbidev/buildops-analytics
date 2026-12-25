"""What happens when data is bad, a build stops, or the city corrects an old report."""
import duckdb
import pytest
from independent import built, expected

from buildops.__main__ import run

REPORTS = ("202605", "202609")
HISTORY = "select * from snapshots.snap_schedules order by schedule_key, dbt_valid_from"


def test_corrections_to_an_old_report_reach_the_results(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    sample.keep_reports(*REPORTS)
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        before, history = built(db), db.execute(HISTORY).fetchall()

    def later(table):
        old = table.reporting_period.eq("202605") & table.completion_date.notna()
        return table.assign(completion_date=table.completion_date.mask(old, "2020-01-01T00:00:00.000"),
                            variance_day=None)

    sample.change("schedule_history", later)
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        assert built(db) == pytest.approx(expected(sample.folder))
        assert built(db)["schedules_delayed"] > before["schedules_delayed"]
        assert db.execute(HISTORY).fetchall() == history


def test_bad_data_stops_the_run_and_a_good_copy_repairs_it(sample, tmp_path, capfd):
    database = tmp_path / "test.duckdb"
    sample.keep_reports(*REPORTS)
    good = (sample.folder / "budget_by_year.csv").read_bytes()

    def wrong(table):
        budget = table.total_budget_city_non_city
        return table.assign(total_budget_city_non_city=budget.mask(table.index == 0, "999999"))

    sample.change("budget_by_year", wrong)
    assert run(sample.folder, database) == 1
    said = capfd.readouterr().out
    assert "budget_matches_yearly_budgets" in said and "stopped at report 202605" in said
    with duckdb.connect(str(database)) as db:
        assert db.execute("select count(*) from raw.builds").fetchone() == (0,)

    (sample.folder / "budget_by_year.csv").write_bytes(good)
    sample.change("budget_by_year", lambda table: table)
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        assert built(db) == pytest.approx(expected(sample.folder))


def test_history_of_a_stopped_build_is_taken_back(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    sample.keep_reports(*REPORTS)
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        history = db.execute(HISTORY).fetchall()
        db.execute("delete from raw.builds where release_id = '202609'")  # as if the last build had stopped
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        columns = [c[0] for c in db.execute(HISTORY).description]
        keep = [i for i, name in enumerate(columns) if name != "dbt_updated_at"]
        again = db.execute(HISTORY).fetchall()
    assert [[row[i] for i in keep] for row in again] == [[row[i] for i in keep] for row in history]
