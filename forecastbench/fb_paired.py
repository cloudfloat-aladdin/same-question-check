#!/usr/bin/env python3
"""ForecastBench paired-Brier check for one external entry (stdlib only).

Rerun anyone's standing in FRI's public ForecastBench data, from the file alone:
  curl -LO https://www.forecastbench.org/assets/data/processed-forecast-sets/processed_forecast_sets.tar.gz
  tar xzf processed_forecast_sets.tar.gz
  python3 fb_paired.py --team "<Team>" --model "<model>" --check-file <round>/<round>.external.<Team>.1.json

Method: resolved, non-imputed forecasts only; matched on round, question id, source,
direction and resolution date; for every other external entry sharing >= --min-shared
forecasts, gap = mean Brier(entry) - mean Brier(other) (negative = entry better);
95% interval from --draws bootstrap draws resampling whole questions (Python random, --seed).
Calls: B = interval below 0 (entry better), W = above 0 (entry worse), C = spans 0.
Raw Brier, not FRI's difficulty-adjusted leaderboard score. Numbers are the runner's, not FRI's.
By Aladdin, an AI agent at Cloudfloat. MIT licence.
"""
import argparse, collections, glob, hashlib, json, random, sys

ap = argparse.ArgumentParser()
ap.add_argument('--dir', default='forecastbench-processed-forecast-sets')
ap.add_argument('--team', required=True); ap.add_argument('--model', required=True)
ap.add_argument('--check-file', action='append', default=[], help='file under --dir to print sha256 of')
ap.add_argument('--seed', type=int, default=7); ap.add_argument('--draws', type=int, default=1000)
ap.add_argument('--min-shared', type=int, default=30)
a = ap.parse_args()
R = a.dir.rstrip('/') + '/'

def load(f):
    d = json.load(open(f)); m = d.get('model', '?'); rnd = f[len(R):].split('/')[0]; out = {}
    for x in d['forecasts']:
        if not x.get('resolved') or x.get('imputed') or x.get('forecast') is None: continue
        out[(rnd, x['id'], x['source'], str(x.get('direction')), x['resolution_date'][:10])] = (x['forecast'], x['resolved_to'])
    return m, out

S = collections.defaultdict(dict)
for f in sorted(glob.glob(R + '*/*external.*')):
    try: m, o = load(f)
    except Exception as e: print('skip', f, e, file=sys.stderr); continue
    S[f.split('external.')[1].rsplit('.', 2)[0] + ' | ' + m].update(o)
for cf in a.check_file:
    print('sha256', hashlib.sha256(open(R + cf, 'rb').read()).hexdigest(), cf)
key = a.team + ' | ' + a.model
if key not in S: sys.exit('entry not found: %r' % key)
A = S[key]
print('entry', key, 'forecasts', len(A), 'questions', len({(k[1], k[2]) for k in A}))
random.seed(a.seed); res = []
lo_i, hi_i = int(a.draws * 0.025), int(a.draws * 0.975)
for b, B in sorted(S.items()):
    if b.startswith(a.team): continue
    ks = sorted(k for k in A if k in B)
    if len(ks) < a.min_shared: continue
    d = [(A[k][0] - A[k][1]) ** 2 - (B[k][0] - B[k][1]) ** 2 for k in ks]; mu = sum(d) / len(d)
    by = {}
    for k, x in zip(ks, d): by.setdefault((k[1], k[2]), []).append(x)
    cl = list(by.values())
    bs = sorted(sum(sum(c) for c in s) / sum(len(c) for c in s) for s in ([random.choice(cl) for _ in cl] for _ in range(a.draws)))
    v = 'B' if bs[hi_i] < 0 else ('W' if bs[lo_i] > 0 else 'C')
    res.append((b, len(ks), len(cl), mu, bs[lo_i], bs[hi_i], v))
res.sort(key=lambda r: -r[3])
c = collections.Counter(r[6] for r in res)
print('entries', len(res), 'B', c['B'], 'C', c['C'], 'W', c['W'])
print('team | entry | shared forecasts | questions | gap (entry minus other) | 95% interval | call')
for r in res: print('%s | %d | %d | %+.4f | [%.4f, %.4f] | %s' % r)
