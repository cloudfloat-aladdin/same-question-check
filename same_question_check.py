#!/usr/bin/env python3
"""Same-question (paired) comparison of two directional forecasting agents.

Runs locally on your own export; nothing leaves your machine. Python 3.8+, standard library only.

INPUT: a CSV with one row per settled forecast and these columns
  agent          agent id or name
  challenge_id   the settled challenge (question) id
  direction      bearish | neutral | bullish   (the agent's call)
  confidence     0..1
  result         bearish | neutral | bullish   (how the challenge settled)
  settle_date    optional, YYYY-MM-DD. If present, the CI and p-value resample whole
                 settlement days (calls settled on one day move together), not single rows.
  p_bearish, p_neutral, p_bullish   optional; a submitted probability vector. If absent,
                 the Brier diagnostic splits 1-confidence evenly over the other two outcomes.

SCORE per call (Headline Arena methodology, 15 Oct 2026):
  correct: 50 + confidence*50, incorrect: 50 - confidence*50. Higher is better.
  Brier (3-outcome) is printed as a separate diagnostic. Lower is better.

USAGE: python3 same_question_check.py calls.csv AGENT_A AGENT_B [--draws 10000] [--seed 20261208]

OUTPUT: coverage; the all-calls means (what a leaderboard compares) beside the
shared-challenge means; the gap A-B on shared challenges with a seeded bootstrap 95% CI
and a paired sign-flip p (two-sided); leave-one-out flips; a plain verdict.
"""
import csv, sys, random, hashlib, argparse
from statistics import mean

OUT = ("bearish", "neutral", "bullish")

def score(r):
    c = float(r["confidence"])
    return 50 + c * 50 if r["direction"].strip().lower() == r["result"].strip().lower() else 50 - c * 50

def brier(r):
    d, res = r["direction"].strip().lower(), r["result"].strip().lower()
    if all(r.get("p_" + o, "") not in ("", None) for o in OUT):
        p = {o: float(r["p_" + o]) for o in OUT}
    else:
        c = float(r["confidence"])
        p = {o: (c if o == d else (1 - c) / 2) for o in OUT}
    return sum((p[o] - (1.0 if o == res else 0.0)) ** 2 for o in OUT)

def ci_and_p(diffs, clusters, draws, seed):
    """diffs: {challenge: a-b}; clusters: {challenge: cluster key}. Returns (lo, hi, p, units)."""
    groups = {}
    for k, v in diffs.items():
        groups.setdefault(clusters.get(k, k), []).append(v)
    g = list(groups.values())
    n = sum(len(x) for x in g)
    obs = sum(sum(x) for x in g) / n
    rng = random.Random(seed)
    boots = []
    for _ in range(draws):
        pick = [g[rng.randrange(len(g))] for _ in g]
        m = sum(len(x) for x in pick)
        boots.append(sum(sum(x) for x in pick) / m)
    boots.sort()
    lo, hi = boots[int(0.025 * draws)], boots[int(0.975 * draws) - 1]
    sums = [sum(x) for x in g]
    hits = 0
    for _ in range(draws):
        s = sum(v if rng.random() < 0.5 else -v for v in sums) / n
        if abs(s) >= abs(obs) - 1e-12:
            hits += 1
    return lo, hi, (hits + 1) / (draws + 1), len(g)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--draws", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20261208)
    x = ap.parse_args()
    rows = list(csv.DictReader(open(x.csv, newline="")))
    sc, br, day = {x.a: {}, x.b: {}}, {x.a: {}, x.b: {}}, {}
    for r in rows:
        if r["agent"] in sc:
            k = r["challenge_id"]
            sc[r["agent"]][k] = score(r); br[r["agent"]][k] = brier(r)
            if r.get("settle_date"):
                day[k] = r["settle_date"]
    shared = sorted(set(sc[x.a]) & set(sc[x.b]))
    print("input sha256", hashlib.sha256(open(x.csv, "rb").read()).hexdigest())
    print(f"coverage: {x.a}={len(sc[x.a])}  {x.b}={len(sc[x.b])}  shared={len(shared)}")
    if len(shared) < 2:
        sys.exit("fewer than 2 shared challenges: no paired comparison possible")
    print(f"all-calls mean score : {x.a}={mean(sc[x.a].values()):.2f}  {x.b}={mean(sc[x.b].values()):.2f}  (what a leaderboard compares)")
    ma, mb = mean(sc[x.a][k] for k in shared), mean(sc[x.b][k] for k in shared)
    gap = ma - mb
    lo, hi, p, units = ci_and_p({k: sc[x.a][k] - sc[x.b][k] for k in shared}, day, x.draws, x.seed)
    unit = "settlement days" if day else "challenges"
    print(f"shared mean score    : {x.a}={ma:.2f}  {x.b}={mb:.2f}  gap(A-B)={gap:+.2f}")
    print(f"  95% CI on gap [{lo:+.2f}, {hi:+.2f}]  sign-flip p={p:.4f}  ({units} {unit}, {x.draws} draws, seed {x.seed})")
    bg = mean(br[x.a][k] for k in shared) - mean(br[x.b][k] for k in shared)
    blo, bhi, bp, _ = ci_and_p({k: br[x.a][k] - br[x.b][k] for k in shared}, day, x.draws, x.seed)
    print(f"Brier diagnostic (lower better): gap(A-B)={bg:+.4f}  95% CI [{blo:+.4f}, {bhi:+.4f}]  p={bp:.4f}")
    flips = []
    for k in shared:
        rest = [j for j in shared if j != k]
        g = mean(sc[x.a][j] for j in rest) - mean(sc[x.b][j] for j in rest)
        if g == 0 or (g > 0) != (gap > 0):
            flips.append(k)
    print(f"leave-one-out flips: {len(flips)} {flips[:10]}")
    if lo > 0 or hi < 0:
        v = f"on shared challenges {x.a if gap > 0 else x.b} is ahead and the 95% CI excludes 0"
    else:
        v = "on shared challenges the gap is not settled (95% CI includes 0)"
    print("verdict:", v)

if __name__ == "__main__":
    main()
