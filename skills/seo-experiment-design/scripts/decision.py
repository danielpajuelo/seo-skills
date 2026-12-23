"""Private, offline preflight. This module has no deployment or outreach capability."""
import argparse
import csv
from datetime import date
import hashlib
import json
import sys

from alternatives import METHODS, study
from daily import read_daily
from design import WINDOWS
from value import economics

LEVELS = ('low', 'high', 'unknown')
OPTIONS = dict(goal=('titles', 'content', 'technical'), risk=LEVELS, impact=LEVELS,
               effort=LEVELS, method=METHODS)
FLAGS = ('source_verified', 'independent', 'preregistered', 'reversible')
RANGES = dict(days=WINDOWS, effect_pct=range(1, 101), delay_days=range(14),
              population_size=range(10**9+1), exposure_cap_pct=range(101))
TASKS = dict(titles='first_click_then_expectation', content='task_then_comprehension',
             technical='inspect_render_canonical_and_indexability')
ACTIONS = dict(missing_day='verify_dates', missing_observations='audit_missing_rows',
               insufficient_units='rethink_cohort', compute_limit='narrow_before_analysis',
               flat_history='check_variation', calibration_alert='audit_simulation',
               below_target='insufficient_sensitivity', passes='candidate')


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Campos duplicados')
    return dict(pairs)


def validate(c):
    required = set(OPTIONS) | set(FLAGS) | set(RANGES)
    if type(c) is not dict or set(c) - {'economics'} != required:
        raise ValueError('Comprueba los campos de templates/brief.json')
    if any(type(c[k]) is not bool for k in FLAGS):
        raise ValueError('Se requieren indicadores booleanos')
    if any(c[k] not in choices for k, choices in OPTIONS.items()):
        raise ValueError('Opción desconocida')
    if any(type(c[k]) is not int or c[k] not in values for k, values in RANGES.items()):
        raise ValueError('Parámetro entero fuera del intervalo')
    if 'economics' in c:
        economics(c['economics'], [])


def decide(c, matrix=None, explore=False):
    validate(c)
    sim = study(matrix, c['method'], c['days'], c['effect_pct'], c['delay_days'],
                explore) if matrix is not None else None
    rows = sim['primary'] if sim else []
    reasons = [ACTIONS[r['status']] for r in rows] or ['no_history']
    if len(rows) == 1:
        reasons.append('single_block')
    reasons.extend(k + '_unchecked' for k in FLAGS if not c[k])
    safe = c['risk'] == 'low' and c['reversible'] and c['exposure_cap_pct'] > 0
    cap = c['population_size'] * c['exposure_cap_pct'] // 100
    fits = bool(rows and cap and len(matrix) <= c['population_size']
                and all(r['selected']//2 <= cap for r in rows))
    if rows and not fits:
        reasons.append('verify_population_or_resize_and_resimulate')
    pilot_data = bool(rows and all(r['selected'] >= 2 and not r['missing'] and
                                   r['status'] in ('below_target', 'passes', 'insufficient_units')
                                   for r in rows))
    if rows and not pilot_data:
        reasons.append('check_pilot_coverage')
    ready = fits and safe and all(c[k] for k in FLAGS) and sim and sim['passes_both']
    if c['risk'] != 'low' or not c['reversible']:
        action = 'review_risk'
    elif c['impact'] != 'high' or c['effort'] == 'unknown':
        action = 'defer_or_clarify_value'
    elif ready:
        action = 'plan_randomized_test'
    elif c['goal'] != 'technical' and (not sim or not c['independent']):
        action = 'research_with_people'
    elif (fits and safe and pilot_data and c['independent'] and
          c['effort'] == 'low' and c['source_verified']):
        action = 'plan_reversible_pilot'
    else:
        action = 'audit_or_redesign'
    if not safe:
        reasons.append('risk_or_scope_unresolved')
    if rows and not c['source_verified'] and action != 'review_risk':
        action = 'audit_source'
    money = economics(c['economics'], rows) if 'economics' in c else None
    if money and action in ('plan_randomized_test', 'plan_reversible_pilot'):
        # Costs here concern collecting the specified binary signal, not UX work.
        if action == 'plan_randomized_test' and any(
                not sc['binary_signal'] or any(v['conservative_net'] <= 0 for v in sc['binary_signal'])
                for sc in money['scenarios']):
            action = 'review_study_cost'
        elif action == 'plan_reversible_pilot':
            action = 'price_pilot_separately'
    frozen = json.dumps(c, sort_keys=True, separators=(',', ':'), allow_nan=False)
    key = hashlib.sha256(frozen.encode()).hexdigest()
    watcher = dict(schema='seo-experiment-watcher/1', brief_sha256=key,
        status='draft', max_treated_pages=cap, exposure_cap_pct=c['exposure_cap_pct'], days=c['days'],
        goal=c['goal'], method=c['method'], delay_days=c['delay_days'],
        metric='organic_clicks', effect_pct=c['effect_pct'],
        pending=['owner', 'cohort_and_assignment', 'start_date', 'data_final_date',
                 'aa_check', 'baseline', 'harm_thresholds', 'rollback', 'approval'],
        monitor=['implementation', 'crawl', 'index_and_exposure', 'organic', 'business'],
        stop='alert_human_on_harm', efficacy='once_at_fixed_end_no_post_filter',
        outcomes=['expand', 'maintain', 'reformulate', 'revert', 'do_nothing'])
    ux = dict(schema='seo-serp-lab/1', brief_sha256=key, status='draft',
              task=TASKS[c['goal']], requires_people=c['goal'] != 'technical',
              pending=['intent', 'market', 'device', 'variants', 'consent_if_people'],
              inference='diagnostic_only')
    return dict(schema='seo-experiment-design/2.0', brief_sha256=key,
                mode='economic' if money else 'simple', action=action, reasons=reasons,
                simulation=sim, economics=money, watcher=watcher, research=ux,
                authorized_to_execute=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('brief')
    parser.add_argument('--start')
    parser.add_argument('--blocks', type=int, choices=(1, 2))
    parser.add_argument('--explore', action='store_true')
    args = parser.parse_args()
    try:
        with open(args.brief, encoding='utf8') as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError()
        c = json.loads(raw, object_pairs_hook=unique)
        validate(c)
        matrix = None
        if args.start is not None:
            start = date.fromisoformat(args.start)
            if args.start != start.isoformat():
                raise ValueError()
            matrix = read_daily(iter(lambda: sys.stdin.readline(4097), ''), start,
                                args.blocks or 2)
        elif args.blocks or args.explore:
            raise ValueError()
        result = decide(c, matrix, args.explore)
        print(json.dumps(result, allow_nan=False))
    except (ValueError, OSError, csv.Error, RecursionError, OverflowError):
        parser.error('Revisa el JSON, la fecha y el CSV local con el contrato de datos.')


if __name__ == '__main__':
    main()
