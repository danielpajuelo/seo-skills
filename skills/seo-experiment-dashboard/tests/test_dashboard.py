import json
import sys
import subprocess
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dashboard as d
from example import example


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / "tests"
    example(folder)
    return folder


def edit(folder, **changes):
    p = folder / "experiment.json"
    d.write(p, json.dumps({**d.read(p), **changes}))


def test_results(root):
    a, b, c = [d.build(root / str(n)) for n in range(3)]
    assert a["result"] is None and a["issues"]["Control alterado"] == 1
    assert b["result"]["lower"] > 0 and b["result"]["pairs"] == 40
    assert c["result"]["lower"] < 0 < c["result"]["upper"]
    assert (root / "demo.html").stat().st_mode & 0o077 == 0


@pytest.mark.parametrize(
    "cfg",
    [
        {"approved": False},
        {"verified": False},
        {"harm_reviewed_through": None},
        {"final_through": "2026-05-10"},
        {"aa_checked": False},
        {"fields": ["h1"]},
    ],
)
def test_gates(root, cfg):
    edit(root / "1", **cfg)
    assert d.build(root / "1")["result"] is None


@pytest.mark.parametrize("col", [3, 4, 5, 6, 7])
def test_check(root, col):
    f = root / "1" / "pages.csv"
    rows = f.read_text().splitlines()
    fields = rows[1].split(",")
    fields[col] = ""
    rows[1] = ",".join(fields)
    f.write_text("\n".join(rows))
    assert d.build(root / "1")["result"] is None


def test_missing_zero_duplicate(root):
    f = root / "1" / "daily.csv"
    rows = f.read_text().splitlines()
    rows[1] = ",".join(rows[1].split(",")[:2] + ["0", "0"])
    f.write_text("\n".join(rows))
    assert not d.build(root / "1")["missing"]
    f.write_text("\n".join(rows + [rows[1]]))
    with pytest.raises(d.ValidationError):
        d.build(root / "1")
    f.write_text("\n".join(rows[:1] + rows[2:]))
    obj = d.build(root / "1")
    assert obj["missing"] == 1 and obj["result"] is None and obj["series"][0]["points"][0][2] == 39


def test_draft(tmp_path):
    p = tmp_path / "plan.json"
    w = dict(schema=d.SCHEMA, metric="organic_clicks", effect_pct=5, days=28)
    d.write(p, json.dumps(dict(synthetic=True, watcher=w)))
    d.ingest(p, tmp_path / "new")
    obj = d.build(tmp_path / "new")
    assert obj["synthetic"] and obj["phase"] == "Borrador"
    w["effect_pct"] = "<script>"
    with pytest.raises(d.ValidationError):
        d.validate_plan(w)


def test_safe(root):
    edit(root / "1", name="</script><script>alert(1)</script>")
    html = root / "report.html"
    d.generate(root, html)
    import base64, hashlib
    text = html.read_text()
    assert text.count("</script>") == 2
    js = text.split("<script>")[1].split("</script>")[0]
    assert "alert(1)" not in js
    key = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    assert f"script-src 'sha256-{key}'" in text
    assert subprocess.run([sys.executable, d.__file__, "--check", root, html]).returncode == 2
    edit(root / "1", as_of="2020-01-01")
    with pytest.raises(d.ValidationError):
        d.build(root / "1")
