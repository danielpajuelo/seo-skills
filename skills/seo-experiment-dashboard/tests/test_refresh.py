import sys
import json
import plistlib
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from dashboard import ValidationError, write
from refresh import run, schedule
from sources import extract, increment
from datetime import date


@pytest.fixture
def project(tmp_path):
    base = tmp_path / "data"
    folder = base / "exp"
    folder.mkdir(parents=True)
    cfg = dict(
        name="Local",
        mode="pilot",
        source_id="x",
        baseline="2025-01-01",
        start="2025-01-02",
        end="2025-01-04",
        final_through="2025-01-02",
        as_of="2025-01-03",
    )
    write(folder / "experiment.json", json.dumps(cfg))
    write(folder / "pages.csv", "page,group,title_expected\n/a,observed,T\n")
    return base, tmp_path / "panel.html", folder, cfg


def test_refresh(project):
    base, out, folder, cfg = project
    calls = []

    def query(b):
        calls.append(b["startDate"])
        assert b["dataState"] == "final"
        return {"rows": [dict(keys=[calls[-1], "/a"], clicks=0, impressions=5)]}

    def source(src):
        return query, lambda u: (200, "<title>T</title>", "")

    def authorize(src, plan):
        assert src == folder and plan == cfg
        return source(src)

    a = run(base, out, authorize=authorize)[0]
    assert len(calls) == 2 and not a["issues"] and not a["pages"][0]["crawl"]
    cfg.update(final_through="2025-01-04", as_of="2025-01-04")
    write(folder / "experiment.json", json.dumps(cfg))
    b = run(base, out, lambda _: (query, lambda u: (404, "", "")))[0]
    assert len(calls) == 4 and b["issues"]["Error HTTP"] == 1 and "2 días" in b["news"]
    cfg["as_of"] = "2025-01-05"
    write(folder / "experiment.json", json.dumps(cfg))
    c = run(base, out, source)[0]
    assert len(calls) == 4 and c["issues"] == b["issues"]
    prior = out.read_bytes()
    write(folder / "pages.csv", "page,group,title_expected\n/b,observed,T\n")
    with pytest.raises(ValidationError):
        run(base, out, source)
    assert prior == out.read_bytes()


def test_parser():
    x = extract(
        "https://example.com/a",
        200,
        '<title>A &amp; B</title><h1>Hola <i>SEO</i></h1><link rel="canonical" href="/b"><meta name="description" content="demo">',
        "noindex",
    )
    assert x == dict(
        title="A & B", h1="Hola SEO", canonical="https://example.com/b", description="demo", indexable="no"
    )
    assert "title" not in extract("", 200, "<title>A</title><title>B</title>")


@pytest.mark.parametrize(
    "bad", [{}, {"error": True}, {"truncated": True}, {"rows": [{"keys": ["2020-01-02", "/a"], "clicks": 2}]}]
)
def test_failure(project, bad):
    base, out, folder, _ = project
    write(folder / "daily.csv", "date,page,clicks\n2025-01-01,/a,1\n")
    run(base, out)
    prior = out.read_bytes()
    with pytest.raises(ValidationError):
        run(base, out, lambda _: (lambda b: bad, None))
    assert out.read_bytes() == prior


def test_schedule(project):
    base, out, _, _ = project
    schedule(base, out, "09:15")
    obj = plistlib.loads(out.with_suffix(".plist").read_bytes())
    assert obj["StartCalendarInterval"] == {"Hour": 9, "Minute": 15}
    assert not out.exists() and "EnvironmentVariables" not in obj
    with pytest.raises(ValidationError):
        schedule(base, out, "25:00")


def test_cut(project):
    base, out, folder, cfg = project
    cfg["auto_dates"] = True
    write(folder / "experiment.json", json.dumps(cfg))

    def query(b):
        if b["dimensions"] == ["date"]:
            return {"rows": [{"keys": ["2025-01-03"]}]}
        return {"rows": [{"keys": [b["startDate"], "/a"], "clicks": 2}]}

    assert run(base, out, lambda _: (query, None))[0]["final"] == "2025-01-03"


def test_duplicate():
    q = lambda b: {"rows": [{"keys": ["2025-01-01", "/a"], "clicks": 1}] * 2}
    with pytest.raises(ValidationError):
        list(increment(q, {"/a"}, date(2025, 1, 1), date(2025, 1, 1)))


def test_offline(project):
    base, out, folder, cfg = project
    write(folder / "daily.csv", "date,page,clicks\n2025-01-01,/a,1\n")
    a = run(base, out)[0]
    assert a["missing"] == 1 and not a["result"]
    assert "noreferrer" in out.read_text()


def test_lock_and_failed_publication(project, monkeypatch):
    import refresh

    base, out, folder, cfg = project
    write(folder / "daily.csv", "date,page,clicks\n2025-01-01,/a,1\n")

    def connect(src):
        with pytest.raises(OSError):
            run(base, out)
        return None, None

    run(base, out, connect)
    prior = out.read_bytes()
    replace = refresh.os.replace

    def interrupted(src, dst):
        if dst == out:
            raise OSError()
        replace(src, dst)

    cfg.update(final_through="2025-01-03")
    write(folder / "experiment.json", json.dumps(cfg))
    monkeypatch.setattr(refresh.os, "replace", interrupted)
    with pytest.raises(OSError):
        run(base, out)
    assert out.read_bytes() == prior
    monkeypatch.undo()
    assert "1 días" in run(base, out)[0]["news"]


def test_early_validation(project):
    base, out, folder, cfg = project
    cfg.update(end="2022-01-01")
    write(folder / "experiment.json", json.dumps(cfg))
    with pytest.raises(ValidationError):
        run(base, out, lambda _: pytest.fail("No consultar"))
