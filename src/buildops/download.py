"""Save a dated copy of the city's tables, and refuse a copy that is not complete."""
import csv
import hashlib
import json
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from buildops.config import RAW, SITE, TABLES, Table


class BadCopy(Exception):
    """The copy is incomplete, damaged or no longer has the expected columns."""


def _get(url: str, tries: int = 4) -> bytes:
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(url, timeout=180) as answer:
                return answer.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 and error.code != 429 or attempt == tries:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries:
                raise
        time.sleep(2 ** attempt)
    raise AssertionError("not reached")


def published(table: Table) -> dict:
    """What the city says about the table now: number of rows and time of the last change."""
    rows = json.loads(_get(f"{SITE}/resource/{table.source_id}.json?$select=count(*)%20as%20n"))[0]["n"]
    about = json.loads(_get(f"{SITE}/api/views/{table.source_id}.json"))
    return {"rows": int(rows), "changed": about["rowsUpdatedAt"]}


def inspect(path: Path, table: Table) -> int:
    """Count the rows, and stop if an expected column is missing."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, [])
        missing = set(table.columns) - set(header)
        if missing:
            raise BadCopy(f"{table.name}: missing columns {sorted(missing)}")
        return sum(1 for _ in reader)


def _fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _save(table: Table, folder: Path) -> dict:
    before = published(table)
    query = urllib.parse.urlencode({"$limit": before["rows"] + 1000, "$order": ":id"})
    path = folder / f"{table.name}.csv"
    path.write_bytes(_get(f"{SITE}/resource/{table.source_id}.csv?{query}"))
    rows = inspect(path, table)
    if published(table) != before:
        raise BadCopy(f"{table.name}: the city changed the table during the download. Run it again.")
    if rows != before["rows"]:
        raise BadCopy(f"{table.name}: {rows:,} rows saved, but the city has {before['rows']:,}")
    changed = datetime.fromtimestamp(before["changed"], UTC).isoformat()
    return {"source_id": table.source_id, "rows": rows, "changed_by_city": changed, "sha256": _fingerprint(path)}


def download(day: str, root: Path = RAW) -> Path:
    """Save all four tables under root/day. A finished copy is never changed."""
    final = root / day
    if final.exists():
        raise BadCopy(f"There is already a copy for {day}: {final}")
    part = root / f"{day}.part"
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    with ThreadPoolExecutor(len(TABLES)) as pool:
        saved = dict(zip([t.name for t in TABLES], pool.map(lambda t: _save(t, part), TABLES), strict=True))
    manifest = {"day": day, "source": SITE, "tables": saved}
    (part / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    part.rename(final)
    return final


def check(folder: Path) -> dict:
    """Prove that a saved copy is complete and unchanged. Returns its manifest."""
    manifest_path = folder / "manifest.json"
    if not manifest_path.exists():
        raise BadCopy(f"{folder}: no manifest.json, so this is not a finished copy")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for table in TABLES:
        path, saved = folder / f"{table.name}.csv", manifest["tables"][table.name]
        if not path.exists() or _fingerprint(path) != saved["sha256"]:
            raise BadCopy(f"{path} is missing or has changed since the download")
        if inspect(path, table) != saved["rows"]:
            raise BadCopy(f"{path}: wrong number of rows")
    return manifest


def latest(root: Path = RAW) -> Path:
    """The newest finished copy."""
    copies = sorted(p.parent for p in root.glob("*/manifest.json"))
    if not copies:
        raise BadCopy("No copy yet. Run: python -m buildops download")
    return copies[-1]
