import json
from pathlib import Path
import subprocess
import sys
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from decision import decide, unique
from alternatives import study
from randomization import enumeration, reject
from value import economics

C = dict(json.loads((ROOT/'templates/brief.json').read_text()), risk='low',
         effort='low', impact='high', reversible=True, source_verified=True,
         independent=True, preregistered=True, population_size=120, exposure_cap_pct=5, delay_days=0)
E = dict(priors=[0, .2, .5, 1], gain=300, loss=100, study_cost=20, waiting_cost=0)


def panel(n=12):
    return np.tile(np.arange(168)%7+1000, (n, 1))


def test_small_design_and_exploration():
    x = panel(8)
    a = decide(C, x, True)
    b = decide(C, x)
    assert a['simulation']['primary'] == b['simulation']['primary']
    assert a['action'] == b['action'] == 'plan_reversible_pilot'
    assert all(r['status']=='insufficient_units' for r in a['simulation']['primary'])
    assert any(r['status']=='passes' for r in a['simulation']['exploration_only'])
    assert decide(dict(C, method='balanced_did'), x)['action']=='plan_randomized_test'
    assert len(enumeration(8, False)) == 70


def test_null_ties_and_exact_resolution():
    for paired,n in ((True,10),(True,12),(False,6),(False,8)):
        grid = enumeration(n, paired)
        sig,_ = reject(grid, grid, grid, None, paired)
        assert sig.all() == (n in (12,8))
        assert not reject(grid*0, grid, grid, None, paired)[0].any()


def test_gaps_and_delay():
    x = panel()
    x[0,50] = -1
    a = decide(C, x, True)
    assert a['action']=='audit_or_redesign'
    assert a['simulation']['primary'][0]['status']=='missing_observations'
    assert sum(r['status']=='sensitivity_only' for r in a['simulation']['exploration_only'])==2
    x[:,52] = -1
    assert study(x,'paired_did',28,5,0,False)['primary'][0]['status']=='missing_day'


def test_safety_and_hash():
    x = panel()
    a = decide(C, x)
    assert a['action']=='plan_randomized_test'
    assert a['watcher']['brief_sha256']==a['research']['brief_sha256']
    assert not a['authorized_to_execute']
    assert decide(C, x[:,:84])['action']!='plan_randomized_test'
    assert decide(dict(C, economics=E), x)['action']=='review_study_cost'
    for k,v in [('risk','high'),('reversible',False),('exposure_cap_pct',0),
                ('preregistered',False),('source_verified',False),('independent',False)]:
        b = decide(dict(C, **{k:v}), x)
        assert b['action']!='plan_randomized_test'
        assert a['brief_sha256']!=b['brief_sha256']


def test_value_limits():
    r=dict(block=1, power=dict(rate=1,low=.99,high=1), null=dict(favorable=0,exact=True),status='passes',fill='strict')
    out=economics(E,[r])
    assert out['break_even']==.25
    assert out['scenarios'][1]['perfect_information']==60
    for v in out['scenarios']:
        assert v['binary_signal'][0]['gross']==v['perfect_information']
    r['power'].update(rate=0, low=0, high=.01)
    assert all(v['binary_signal'][0]['gross']==0 for v in economics(E,[r])['scenarios'])
    assert not economics(E,[])['scenarios'][1]['binary_signal']


@pytest.mark.parametrize('bad',[dict(impact=1),dict(days=True),dict(days=15),
 dict(effect_pct=1.5),dict(delay_days=14),dict(source_verified=1),dict(unexpected_field='x'),
 dict(economics=dict(E,priors=[1.1])),dict(economics=dict(E,loss=float('nan')))])
def test_bad_input(bad):
    with pytest.raises(ValueError):
        decide(dict(C,**bad))


def test_cli(tmp_path):
    with pytest.raises(ValueError):
        unique([('days',28),('days',14)])
    path=tmp_path/'brief.json'
    path.write_text(json.dumps(C))
    cmd=[sys.executable,str(ROOT/'scripts/decision.py'),str(path)]
    assert json.loads(subprocess.check_output(cmd))['action']=='research_with_people'
    error=subprocess.run(cmd+['--start','2024-01-01'],input=b'date,page,clicks\nsecret',
                         capture_output=True)
    assert error.returncode and b'secret' not in error.stderr


def test_exposure_limit_requires_resimulation():
    for population, pct in [(0, 100), (120, 4), (11, 100)]:
        out = decide(dict(C, population_size=population, exposure_cap_pct=pct), panel())
        assert out['action']=='audit_or_redesign'
        assert 'verify_population_or_resize_and_resimulate' in out['reasons']
    assert decide(C, panel())['watcher']['max_treated_pages']==6


def test_no_false_positives_observed_is_not_certainty():
    from paired import wilson
    row=dict(block=1, status='passes', fill='strict', power=wilson(1800,2000),
             null=dict(exact=False, favorable=0, favorable_interval=wilson(0,2000)))
    money=dict(E, gain=1000, loss=1000, priors=[.001], study_cost=.5)
    signal=economics(money,[row])['scenarios'][0]['binary_signal'][0]
    assert signal['net']>0 and signal['conservative_net']<0
    assert signal['posterior_if_positive'] is None
    assert signal['posterior_positive_range'][0]<1


def test_pilot_needs_retained_pages_and_no_hidden_gaps():
    x = panel(4)
    for offset in (0,84):
        x[0,offset+48] = -1
    assert decide(C,x)['action']=='audit_or_redesign'
    assert decide(C,panel(1))['action']=='audit_or_redesign'
    assert decide(C,panel(4)*0)['action']=='audit_or_redesign'
