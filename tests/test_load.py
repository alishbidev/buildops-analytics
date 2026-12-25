import duckdb

from buildops.config import TABLES
from buildops.load import Copy


def load_all(folder, database) -> list[dict]:
    with Copy(folder, database) as copy:
        return [copy.load(release) for release in copy.releases]


def test_every_row_is_loaded_once_and_unchanged(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    assert {state for done in load_all(sample.folder, database) for state in done.values()} == {"loaded"}
    assert {state for done in load_all(sample.folder, database) for state in done.values()} == {"unchanged"}
    with duckdb.connect(str(database)) as db:
        for table in TABLES:
            columns = ", ".join(table.columns)
            file = f"read_csv('{(sample.folder / table.name).as_posix()}.csv', all_varchar = true)"
            for one, other in ((f"raw.{table.name}", file), (file, f"raw.{table.name}")):
                left = db.execute(f"select {columns} from {one} except all select {columns} from {other}").fetchall()
                assert left == [], table.name


def test_a_budget_between_two_reports_arrives_with_the_next_one(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    load_all(sample.folder, database)
    with duckdb.connect(str(database)) as db:
        assert db.execute("select count(*) from raw.budget_history "
                          "where year_month_reported > _release_id").fetchone() == (0,)
        assert db.execute("select distinct _release_id from raw.budget_history "
                          "where year_month_reported = '202602'").fetchall() == [("202605",)]


def test_a_corrected_report_replaces_the_old_one(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    load_all(sample.folder, database)
    with Copy(sample.folder, database) as copy:
        copy.mark_built("202309")
    sample.change("project_reports", lambda t: t.assign(
        total_budget=t.total_budget.where(t.reporting_period != "202309", "777")))
    done = load_all(sample.folder, database)
    assert [release["project_reports"] for release in done].count("replaced") == 1
    with duckdb.connect(str(database)) as db:
        assert db.execute("select distinct total_budget from raw.project_reports "
                          "where reporting_period = '202309'").fetchall() == [("777",)]
        assert db.execute("select release_id from raw.loads where revisions > 0").fetchall() == [("202309",)]
