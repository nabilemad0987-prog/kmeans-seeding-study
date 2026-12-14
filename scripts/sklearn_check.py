#!/usr/bin/env python3
"""Library cross-check (not a timed baseline).

Runs scikit-learn's KMeans with init='k-means++', n_init=1 and the same k on the
same instances, 20 seeds each, and reports how its objective distribution compares
with this repository's K-means++. sklearn draws its own random stream and uses a
relative tolerance, so the two are not paired; this checks that the
self-implemented version is in the same regime and is not silently worse.

  python3 scripts/sklearn_check.py
"""
import json, os
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]
INSTS = ["iris", "wine", "blobs_10000", "optdigits", "segmentation"]
SEEDS = 20

raw = pd.read_csv(os.path.join(ROOT, "results", "raw_runs.csv"))
rows = []
for inst in INSTS:
    m = MAN[inst]
    X = np.fromfile(os.path.join(ROOT, "data", m["file"]), dtype=np.float32).reshape(m["n"], m["d"])
    ours = raw[(raw.instance == inst) & (raw.strategy == "kmeanspp") & (raw.seed < SEEDS)].inertia.values
    sk = []
    for s in range(SEEDS):
        km = KMeans(n_clusters=m["k"], init="k-means++", n_init=1, random_state=s,
                    max_iter=300, tol=1e-4, algorithm="lloyd").fit(X)
        sk.append(float(km.inertia_))
    sk = np.array(sk)
    rows.append(dict(instance=inst, k=m["k"], seeds=SEEDS,
                     ours_median=float(np.median(ours)), ours_min=float(ours.min()),
                     sklearn_median=float(np.median(sk)), sklearn_min=float(sk.min()),
                     median_ratio=float(np.median(ours) / np.median(sk))))
    print(f"{inst:14s} ours median {np.median(ours):12.1f}  sklearn median {np.median(sk):12.1f}  ratio {np.median(ours)/np.median(sk):.4f}")

out = os.path.join(ROOT, "results", "tables", "table5_sklearn_check.csv")
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
