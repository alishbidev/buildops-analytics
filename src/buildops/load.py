"""Load a saved copy into the raw tables, one report at a time, exactly as published."""
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from buildops.config import TABLES, Table

LOADS = """
create table if not exists raw.loads (
    release_id varchar, table_name varchar, row_count bigint, fingerprint varchar, file_name varchar,
    loaded_at timestamp, revisions integer, primary key (release_id, table_name))
"""
BUILDS = "create table if not exists raw.builds (release_id varchar primary key, built_at timestamp)"


class Copy:
    """A saved copy, ready to be loaded report by report."""

    def __init__(self, folder: Path, database: Path):
        self.folder = folder
        database.parent.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(str(database))
        self.db.execute("create schema if not exists raw")
        self.db.execute(LOADS)
        self.db.execute(BUILDS)
        for table in TABLES:
            columns = ", ".join(table.columns)
            self.db.execute(
                f"create temp table new_{table.name} as "
                f"select {columns}, row_number() over () as _file_row "
                f"from read_csv(?, all_varchar = true, header = true, parallel = false)",
                [str(folder / f"{table.name}.csv")])
            typed = ", ".join(f"{c} varchar" for c in table.columns)
            self.db.execute(f"create table if not exists raw.{table.name} ({typed}, _release_id varchar, "
                            f"_file_name varchar, _file_row bigint, _loaded_at timestamp)")
        self.releases = [r for (r,) in self.db.execute(
            "select distinct reporting_period from new_project_reports order by 1").fetchall()]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def _rows_of(self, table: Table, release: str) -> str:
        """A budget from between two reports arrives with the next report."""
        earlier = max((r for r in self.releases if r < release), default="")
        upper = "" if release == self.releases[-1] else f" and {table.period} <= '{release}'"
        return f"{table.period} > '{earlier}'{upper}"

    def load(self, release: str) -> dict[str, str]:
        """Load one report. Unchanged tables are left alone, so running this twice is safe."""
        done = {}
        self.db.execute("begin")
        try:
            for table in TABLES:
                done[table.name] = self._load_table(table, release)
            self.db.execute("commit")
        except Exception:
            self.db.execute("rollback")
            raise
        return done

    def is_built(self, release: str) -> bool:
        return self.db.execute("select 1 from raw.builds where release_id = ?", [release]).fetchone() is not None

    def undo_history(self, release: str) -> None:
        """Take back what a build that stopped halfway wrote to the snapshot for this report."""
        exists = self.db.execute("select 1 from information_schema.tables where table_schema = 'snapshots' "
                                 "and table_name = 'snap_schedules'").fetchone()
        if exists:
            day = f"{release[:4]}-{release[4:]}-01"
            self.db.execute("delete from snapshots.snap_schedules where dbt_valid_from = ?::timestamp", [day])
            self.db.execute("update snapshots.snap_schedules set dbt_valid_to = null "
                            "where dbt_valid_to = ?::timestamp", [day])

    def mark_built(self, release: str) -> None:
        """Remember that dbt finished this report. Without this mark, the next run builds it again."""
        self.db.execute("insert or replace into raw.builds values (?, now()::timestamp)", [release])

    def _load_table(self, table: Table, release: str) -> str:
        where = self._rows_of(table, release)
        text = " || '|' || ".join(f"coalesce({c}, '~')" for c in table.columns)
        rows, fingerprint = self.db.execute(
            f"select count(*), md5(coalesce(string_agg(md5({text}), '' order by md5({text})), '')) "
            f"from new_{table.name} where {where}").fetchone()
        known = self.db.execute("select fingerprint, revisions from raw.loads where release_id = ? and table_name = ?",
                                [release, table.name]).fetchone()
        if known and known[0] == fingerprint:
            return "unchanged"
        # Only a change to a report that was already built counts as a correction by the city.
        revisions = known[1] + self.is_built(release) if known else 0
        name, now = f"{self.folder.name}/{table.name}.csv", datetime.now(UTC).replace(tzinfo=None)
        self.db.execute(f"delete from raw.{table.name} where _release_id = ?", [release])
        self.db.execute(f"insert into raw.{table.name} select {', '.join(table.columns)}, ?, ?, _file_row, ? "
                        f"from new_{table.name} where {where}", [release, name, now])
        self.db.execute("insert or replace into raw.loads values (?, ?, ?, ?, ?, ?, ?)",
                        [release, table.name, rows, fingerprint, name, now, revisions])
        return "replaced" if known else "loaded"
