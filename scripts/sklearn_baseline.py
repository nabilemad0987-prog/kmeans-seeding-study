# -*- coding: utf-8 -*-
"""scikit-learn's KMeans as a timed competitor on the same eleven instances.

Same measurement protocol as the C++ harness: one warm-up fit per (instance, init)
discarded, then 40 timed fits with seeds 0..39, wall clock around fit() only,
one thread. n_init=1 so the unit is a single restart and pairs with our runs.

Two inits are measured because they are the two library rules that have a
counterpart in the study: init="random" pairs with our uniform-random seeding and
init="k-means++" pairs with our K-means++ seeding.

Writes results/sklearn_runs.csv.
"""
import csv, json, os, sys, time
import numpy as np
from threadpoolctl import threadpool_limits
from sklearn.cluster import KMeans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]
OUT = os.path.join(ROOT, "results", "sklearn_runs.csv")

INST = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000",
        "blobs3_1000", "blobs3_5000", "blobs3_10000",
        "wine", "optdigits", "segmentation", "mnist"]
INITS = ["random", "k-means++"]
SEEDS = 40
WARMUP_SEED = 987654
COLS = ["instance", "n", "d", "k", "init", "seed", "inertia", "iters", "time_ms"]


def main():
    rows = []
    with threadpool_limits(limits=1):
        for inst in INST:
            m = MAN[inst]
            n, d, k = int(m["n"]), int(m["d"]), int(m["k"])
            X = np.fromfile(os.path.join(ROOT, "data", m["file"]),
                            dtype=np.float32).reshape(n, d).astype(np.float64)
            for init in INITS:
                KMeans(n_clusters=k, init=init, n_init=1, max_iter=300, tol=1e-4,
                       random_state=WARMUP_SEED, algorithm="lloyd").fit(X)  # discarded
                for seed in range(SEEDS):
                    km = KMeans(n_clusters=k, init=init, n_init=1, max_iter=300, tol=1e-4,
                                random_state=seed, algorithm="lloyd")
                    t0 = time.perf_counter()
                    km.fit(X)
                    ms = (time.perf_counter() - t0) * 1000.0
                    rows.append(dict(instance=inst, n=n, d=d, k=k, init=init, seed=seed,
                                     inertia="%.6f" % km.inertia_,
                                     iters=int(km.n_iter_), time_ms="%.4f" % ms))
                print("%-14s %-10s done" % (inst, init)); sys.stdout.flush()
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT, len(rows), "rows")


if __name__ == "__main__":
    main()
