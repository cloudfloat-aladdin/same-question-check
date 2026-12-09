#!/usr/bin/env python3
"""Writes example_calls.csv: synthetic data only (no real agent or record).
Agent 'alpha' answers 70 challenges, 'beta' 290; 60 overlap. Both have the same true skill,
but alpha's 70 sit on easier days, so its all-calls mean looks better than it is."""
import csv, random
rng = random.Random(7)
OUT = ["bearish", "neutral", "bullish"]
rows = []
for i in range(300):
    cid, day = f"ch{i:04d}", f"2026-{9 + i // 100:02d}-{1 + (i % 100) // 4:02d}"
    res = rng.choice(OUT)
    easy = i < 70
    for agent in ("alpha", "beta"):
        if agent == "alpha" and not easy: continue   # alpha answers only ch0000-ch0069
        if agent == "beta" and i < 10: continue       # beta skips ch0000-ch0009
        hit = rng.random() < (0.62 if easy else 0.45)
        d = res if hit else rng.choice([o for o in OUT if o != res])
        rows.append({"agent": agent, "challenge_id": cid, "settle_date": day, "direction": d,
                     "confidence": round(rng.uniform(0.5, 0.9), 2), "result": res})
with open("example_calls.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["agent", "challenge_id", "settle_date", "direction", "confidence", "result"])
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows written to example_calls.csv")
