import io
import sys
from pathlib import Path
from datetime import date

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import power
from design import audit, compare
from search_console import collect

START = date(2024, 1, 1)


def test_collection():
    out = io.StringIO()
    def query(body):
        assert body["dataState"] == "final" and body["dimensions"] == ["date", "page"]
        return {"rows": [{"keys": [body["startDate"], "https://example.com/page1"], "clicks": 0.0}]}
    collect(query, START, 1, out)
    out.seek(0)
    matrix = power.read_daily(out, START, 1)
    assert matrix.shape == (1, 84) and not matrix.any()
    assert audit(matrix)["windows"][0]["status"] == "insufficient_pairs"


@pytest.mark.parametrize("response", [{}, {"error": {}}, {"rows": [{"keys": []}]}])
def test_bad_response(response):
    with pytest.raises(ValueError):
        collect(lambda body: response, START, 1, io.StringIO())


def test_grid():
    matrix = power.read_daily(power.demo_rows(), START, 2)
    assert all(r["status"] == "ready_for_simulation" for r in audit(matrix)["windows"])
    report = compare(matrix, 5, [10, 5], 7, 6731)
    assert report["candidate_days"] == []
    assert report["smallest_tested_passing_pct"]["42"] == 10
    assert compare(matrix[:, :84], 10, [10], 0, 1)["candidate_days"] == []
    matrix[:, 60] = -1
    assert audit(matrix)["windows"][1]["status"] == "missing_day"


@pytest.mark.parametrize("page", ["invalid", "https://example.com/a b", "https://example.com:invalid/"])
def test_invalid_page(page):
    with pytest.raises(ValueError):
        power.read_daily(["date,page,clicks\n", f"2024-01-01,{page},3\n"], START, 1)
