import io
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import power
import paired
import design


def read(rows):
    return power.read_daily(io.StringIO("date,unit,clicks\n" + rows), date(2024, 1, 1), 1)


@pytest.mark.parametrize('bad', [
    '2024-01-01,a,-1', '2024-01-01,a,2.1', '2024-01-01,a,',
    '2023-12-31,a,2', '2024-04-01,a,3', '2024-02-31,a,2',
    '2024-01-01,a,1\n2024-01-01,a,2', '2024-01-01,=formula,2',
    '2024-01-01,https://example.org,2', '2024-01-01,a,1,extra'])
def test_bad_row(bad):
    with pytest.raises(ValueError):
        read(bad)


def test_missing_differs_from_zero():
    assert read('2024-01-01,u,0')[0, :2].tolist() == [0, -1]


@pytest.mark.parametrize('k', [5, 6, 10])
def test_exact_paired_ties(k):
    diffs = np.array([[1]*k, [0]*k])
    assert paired.pvalues(diffs, np.random.default_rng(1)).tolist() == [2/2**k, 1]


def test_placebo_enumeration():
    grid = ((np.arange(128)[:,None] >> np.arange(7)) & 1)*2-1
    assert (paired.pvalues(grid*(2**np.arange(7)), np.random.default_rng(1)) <= .05).sum() == 6


def test_monte_carlo_plus_one():
    p = paired.pvalues(np.array([[1]*32, [0]*32]), np.random.default_rng(1))
    assert p.tolist() == [.001, 1.0]


def test_low_resolution():
    out = design.plan(np.ones((11,168), dtype=int))
    assert not out['candidate_days']
    assert all(r['status']=='insufficient_pairs' for r in out['windows'])


def test_coverage_blocks_decision():
    data = np.ones((12,84), dtype=int)
    data[:, 52] = -1
    out = design.plan(data, exploratory=True)
    assert all(r['status']=='missing_day' for r in out['windows'])


def test_never_select_on_post():
    data = np.full((13,168), 100)
    data[0, 42] = -1
    strict = design.plan(data, pct=50)
    assert strict['windows'][0]['status']=='missing_observations'
    out = design.plan(data, pct=50, exploratory=True)
    assert out['windows'][0]['pairs']==6
    assert out['windows'][0]['status']=='exploratory'
    assert not out['candidate_days']


def test_known_effect_and_delay():
    counts = np.full(24, 1000)
    def rate(exposed):
        return paired.simulate(counts, counts, exposed, 14, 20, 42, trials=100)['rate']
    assert rate(counts)==1
    assert rate(counts*0)==0


def test_replication_and_determinism():
    data = np.full((12,168), 100)
    data[:, ::2] += 1
    out = design.plan(data)
    assert out == design.plan(data)
    assert out['candidate_days']==[14,28,42]
    assert not design.plan(data[:, :84])['candidate_days']


def test_placebo_excess(monkeypatch):
    monkeypatch.setattr(design, 'simulate', lambda *args:paired.wilson(99,100))
    result = design.plan(np.tile(np.arange(168), (12,1)))
    assert not result['candidate_days']
    assert all(w['status']=='placebo_excess' for w in result['windows'])


@pytest.fixture
def cli(monkeypatch, capsys):
    def invoke(args, source=""):
        monkeypatch.setattr(sys, "argv", ["power.py", "--start", "2024-01-01", *args])
        monkeypatch.setattr(sys, "stdin", io.StringIO(source))
        power.main()
        output = capsys.readouterr()
        assert not output.err
        return json.loads(output.out)
    return invoke


def test_cli_synthetic_and_no_id(cli):
    rows = ''.join(power.demo_rows()).replace('u00','unitExample')
    report = cli(['-', '--effect', '10'], rows)
    assert 'unitExample' not in json.dumps(report)
    assert len(report['windows'])==6 and report['candidate_days']


def test_flat_history_blocks_recommendation():
    result = design.plan(np.full((12,168), 10))
    assert not result['candidate_days']
    assert all(r['status']=='flat_history' for r in result['windows'])


def test_private_trace_is_opt_in(cli):
    import hashlib
    csv = 'date,unit,clicks\n2024-01-01,a,0\n'
    assert 'csv_utf8_sha256' not in cli(['-'], csv)
    assert cli(['-', '--provenance'], csv)['csv_utf8_sha256'] == hashlib.sha256(csv.encode()).hexdigest()


def test_fixture_is_entirely_reproducible():
    from datetime import timedelta
    rng = np.random.default_rng(986)
    rows = ['date,unit,clicks']
    for i in range(24):
        for day, value in enumerate(rng.poisson(12+4*(i//2), size=168)):
            rows.append(f'{date(2024,1,1)+timedelta(days=day)},u{i:02d},{value}')
    assert ''.join(power.demo_rows()).splitlines() == rows


def test_demo_mode(cli):
    result = cli(['--demo', '--delay', '7'])
    assert result['synthetic'] and not result['candidate_days']
    with pytest.raises(SystemExit) as exc:
        cli(['--demo', '-'])
    assert exc.value.code == 2


def test_oversized_input_is_rejected():
    with pytest.raises(ValueError):
        read("2024-01-01," + "u" * 300 + ",1")
