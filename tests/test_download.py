import json

import pytest

from buildops import download as d
from buildops.config import TABLES


@pytest.fixture
def city(monkeypatch):
    """A pretend city website. Tests change what it publishes."""
    state = {"rows": 2, "claimed": 2, "changed": 1000, "header": None, "asked": 0}

    def get(url, tries=4):
        table = next(t for t in TABLES if t.source_id in url)
        if "/api/views/" in url:
            state["asked"] += 1
            return json.dumps({"rowsUpdatedAt": state["changed"] + state.get("drift", 0) * state["asked"]}).encode()
        if "count" in url:
            return json.dumps([{"n": str(state["claimed"])}]).encode()
        header = state["header"] or table.columns
        return "\n".join([",".join(header)] + [",".join("x" for _ in header)] * state["rows"]).encode()

    monkeypatch.setattr(d, "_get", get)
    return state


def test_a_finished_copy_passes_the_check(city, tmp_path):
    folder = d.download("2026-12-24", tmp_path)
    assert {t["rows"] for t in d.check(folder)["tables"].values()} == {2}
    assert d.latest(tmp_path) == folder


@pytest.mark.parametrize("fault, message", [
    ({"claimed": 3}, "but the city has"),
    ({"header": ("reporting_period",)}, "missing columns"),
    ({"drift": 1}, "changed the table during the download"),
])
def test_a_bad_download_leaves_no_copy(city, tmp_path, fault, message):
    city.update(fault)
    with pytest.raises(d.BadCopy, match=message):
        d.download("2026-12-24", tmp_path)
    with pytest.raises(d.BadCopy, match="No copy yet"):
        d.latest(tmp_path)


def test_a_finished_copy_is_never_overwritten(city, tmp_path):
    d.download("2026-12-24", tmp_path)
    with pytest.raises(d.BadCopy, match="already a copy"):
        d.download("2026-12-24", tmp_path)


def test_a_damaged_copy_is_refused(city, tmp_path):
    folder = d.download("2026-12-24", tmp_path)
    with (folder / "budget_history.csv").open("a") as file:
        file.write("\nextra")
    with pytest.raises(d.BadCopy, match="has changed since the download"):
        d.check(folder)
