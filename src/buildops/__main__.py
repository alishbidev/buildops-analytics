"""python -m buildops download | check | run | dbt ..."""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

from dbt.cli.main import dbtRunner

from buildops.config import DATABASE, DBT, RAW
from buildops.download import BadCopy, check, download, latest
from buildops.load import Copy


def dbt(*args: str, database: Path = DATABASE) -> bool:
    """Run dbt on the local database, inside this process: starting it anew for every report is slow."""
    os.environ["BUILDOPS_DB"] = str(database.resolve())
    places = ["--project-dir", str(DBT), "--profiles-dir", str(DBT)]
    return dbtRunner().invoke([*args, *places]).success


def _load(copy: Copy, release: str) -> bool:
    """Load one report and say what is new. Returns whether anything is."""
    news = {name: state for name, state in copy.load(release).items() if state != "unchanged"}
    print(f"Report {release}: {news or 'no changes'}", flush=True)
    return bool(news)


def run(folder: Path, database: Path = DATABASE) -> int:
    """Bring the database up to date with a saved copy.

    Corrections to reports that were built before are loaded together and built once. They change the results, but
    not the recorded history. New reports are loaded and built one by one, so history is recorded as it happened.
    """
    check(folder)
    if not (DBT / "dbt_packages").exists() and not dbt("deps", database=database):
        return 1
    with Copy(folder, database) as copy:
        old = [release for release in copy.releases if copy.is_built(release)]
        new = [release for release in copy.releases if release not in old]
        # A list, not a generator: every old report must be loaded, even after the first change.
        corrected = any([_load(copy, release) for release in old])
    if corrected or not new:
        print("\n== Building the known reports again", flush=True)
        if not dbt("--log-level", "warn", "build", "--exclude-resource-type", "snapshot", database=database):
            print("The build stopped. Fix the cause and run the same command again.")
            return 1
    for release in new:
        print()
        with Copy(folder, database) as copy:
            copy.undo_history(release)
            _load(copy, release)
        # Unit tests check the code, not the data, so once is enough.
        only_data = [] if release == new[-1] else ["--exclude-resource-type", "unit_test"]
        if not dbt("--log-level", "warn", "build", *only_data, database=database):
            print(f"The build stopped at report {release}. Fix the cause and run the same command again.")
            return 1
        with Copy(folder, database) as copy:
            copy.mark_built(release)
    print("\nAll reports are loaded, built and tested.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m buildops")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("download").add_argument("--day", default=date.today().isoformat())
    for name in ("check", "run"):
        commands.add_parser(name).add_argument("--copy", type=Path, help="folder of a saved copy; default: the newest")
    commands.add_parser("dbt", add_help=False)
    options, rest = parser.parse_known_args(argv)
    if rest and options.command != "dbt":
        parser.error(f"unknown arguments: {' '.join(rest)}")
    try:
        if options.command == "download":
            folder = download(options.day, RAW)
            print(f"Saved and checked: {folder}")
            return 0
        if options.command == "dbt":
            return 0 if dbt(*rest) else 1
        folder = options.copy or latest(RAW)
        if options.command == "check":
            for name, table in check(folder)["tables"].items():
                print(f"{name:18}{table['rows']:>9,} rows, complete and unchanged")
            return 0
        return run(folder)
    except BadCopy as problem:
        print(f"Stopped: {problem}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
