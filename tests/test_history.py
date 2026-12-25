"""All eleven reports of the sample, one after another."""
import duckdb
import pytest
from independent import built, expected

from buildops.__main__ import run

VERSION_OF_EACH_REPORT = """
select count(*), count(versions.schedule_key)
from intermediate.int_schedule_reports as reports
left join snapshots.snap_schedules as versions
    on reports.schedule_key = versions.schedule_key and reports.report_date >= versions.dbt_valid_from
    and (reports.report_date < versions.dbt_valid_to or versions.dbt_valid_to is null)
"""


def test_all_reports_give_the_independent_results_and_a_full_history(sample, tmp_path):
    database = tmp_path / "test.duckdb"
    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        assert built(db) == pytest.approx(expected(sample.folder))
        rows, with_version = db.execute(VERSION_OF_EACH_REPORT).fetchone()
        assert rows == with_version > 0
        impossible = "select count(*) from staging.stg_schedule_history where is_impossible_date"
        assert db.execute(impossible).fetchone() == (1,)
        versions = db.execute("select count(*) from snapshots.snap_schedules").fetchone()

    assert run(sample.folder, database) == 0
    with duckdb.connect(str(database)) as db:
        assert db.execute("select count(*) from snapshots.snap_schedules").fetchone() == versions
