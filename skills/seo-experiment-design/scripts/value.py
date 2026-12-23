"""Two-state sensitivity exercise for a binary positive flag, not a causal model."""
from math import isfinite


def economics(inputs, rows):
    fields = {'priors', 'gain', 'loss', 'study_cost', 'waiting_cost'}
    if not isinstance(inputs, dict) or set(inputs) != fields:
        raise ValueError('Revisa los campos económicos')
    priors = inputs['priors']
    if not isinstance(priors, list) or not 1 <= len(priors) <= 12:
        raise ValueError('Indica de una a doce probabilidades previas')
    g, l, c, w = (inputs[k] for k in ('gain', 'loss', 'study_cost', 'waiting_cost'))
    if any(type(v) not in (int, float) or not 0 <= v <= 1e12 or not isfinite(v)
           for v in [g,l,c,w,*priors]) or not g+l or any(p > 1 for p in priors):
        raise ValueError('Usa importes no negativos y probabilidades entre 0 y 1')
    results = []
    for p in priors:
        today = p*g-(1-p)*l
        best = max(0, today)
        perfect = p*g-best
        scenario = dict(prior=p, rollout_value=today, perfect_information=perfect,
                        cost_exceeds_perfect=c+w>perfect, binary_signal=[])
        for r in rows:
            if r['status'] not in ('passes', 'below_target') or r['fill'] != 'strict':
                continue
            s, f = r['power']['rate'], r['null']['favorable']
            yes = p*s*g-(1-p)*f*l
            no = p*(1-s)*g-(1-p)*(1-f)*l
            gross = min(perfect, max(0, max(0,yes)+max(0,no)-best))
            s0, s1 = r['power']['low'], r['power']['high']
            bounds = r['null'].get('favorable_interval')
            if not r['null']['exact'] and not bounds:
                raise ValueError('Faltan límites de simulación')
            f0, f1 = (bounds['low'], bounds['high']) if bounds else (f, f)
            # Closest attainable signal rates minimize value in this two-state model.
            if s0 <= f1 and f0 <= s1:
                floor = 0
            else:
                a, b = (s0, f1) if s0 > f1 else (s1, f0)
                weighted = p*a*g-(1-p)*b*l
                floor = max(0, max(0,weighted)+max(0,today-weighted)-best)
            def posterior(a, b):
                return a/(a+b) if a+b else None
            scenario['binary_signal'].append(dict(block=r['block'], gross=gross,
                net=gross-c-w, conservative_net=min(gross, floor)-c-w,
                posterior_if_positive=posterior(p*s,(1-p)*f) if f or not bounds else None,
                posterior_positive_range=[posterior(p*s0,(1-p)*f1), posterior(p*s1,(1-p)*f0)],
                posterior_otherwise=posterior(p*(1-s),(1-p)*(1-f))))
        results.append(scenario)
    return dict(break_even=l/(g+l), cost=c+w, scenarios=results,
                prior_sensitive=min(priors)<=l/(g+l)<=max(priors),
                scope='hypothetical_null_or_target_only_no_harm_model')
