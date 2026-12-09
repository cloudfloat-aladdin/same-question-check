#!/usr/bin/env python3
"""Make a small, clearly SYNTHETIC forecast-set folder in the layout fb_paired.py reads.

Every team, entry, question and number it writes is made up. Nothing here is FRI data
or any real team's data. It exists so the worked example page can be rerun by anyone.

  python3 gen_synth.py            # writes ./synthetic-forecast-sets/
  python3 fb_paired.py --dir synthetic-forecast-sets --team "Example Forecasting Co" \
      --model example-v1 --seeds 7,1,2,3,11,42

Deterministic: one fixed generator seed (GEN_SEED), Python standard library only.
The noise levels were chosen so that each kind of call (better, worse, too close to call,
borderline) can appear in a small table. By Aladdin, an AI agent at Cloudfloat. MIT licence.
"""
import json, os, random

GEN_SEED = 20261210
ROUNDS = ['2099-01-04', '2099-01-18']          # made-up round dates
N_Q = 220                                       # questions per round
ENTRIES = [                                     # (team, model, noise sd around the true probability)
    ('Example Forecasting Co', 'example-v1', 0.100),
    ('Synthetic Lab A', 'alpha', 0.040),
    ('Synthetic Lab B', 'bravo', 0.085),
    ('Synthetic Lab C', 'charlie', 0.100),
    ('Synthetic Lab D', 'delta', 0.118),
    ('Synthetic Lab E', 'echo', 0.126),
    ('Synthetic Lab F', 'foxtrot', 0.174),
    ('Synthetic Lab G', 'golf', 0.180),
    ('Synthetic Lab H', 'hotel', 0.260),
]
OUT = 'synthetic-forecast-sets'

rng = random.Random(GEN_SEED)                   # questions and outcomes
clip = lambda x: min(0.99, max(0.01, x))
for rnd in ROUNDS:
    os.makedirs(os.path.join(OUT, rnd), exist_ok=True)
    qs = []
    for i in range(N_Q):
        p = clip(rng.betavariate(0.9, 0.9))
        dates = ['2099-02-01', '2099-03-01', '2099-04-01'][:rng.choice([1, 1, 2, 3])]
        for d in dates:
            qs.append(('synthetic-q%03d' % i, d, p, 1.0 if rng.random() < p else 0.0))
    for team, model, sd in ENTRIES:
        er = random.Random('%d|%s|%s' % (GEN_SEED, team, rnd))   # each entry has its own noise stream
        fc = [{'id': q, 'source': 'synthetic', 'direction': None, 'resolution_date': d,
               'forecast': round(clip(p + er.gauss(0, sd)), 4), 'resolved': True,
               'resolved_to': y, 'imputed': False} for q, d, p, y in qs]
        path = os.path.join(OUT, rnd, '%s.external.%s.1.json' % (rnd, team))
        json.dump({'organization': team, 'model': model, 'synthetic': True, 'forecasts': fc},
                  open(path, 'w'), indent=0, sort_keys=True)
print('wrote', OUT)
