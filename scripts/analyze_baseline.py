# -*- coding: utf-8 -*-
"""Tables for the library baseline: scikit-learn KMeans against our own runs.

Per instance and per initialisation rule that has a counterpart in the study
(init="random" against our uniform-random seeding, init="k-means++" against our
K-means++ seeding): median inertia, IQR, failure rate against the best objective
found on that instance by any method, and median wall clock.

Writes results/tables/table7_sklearn.csv.
"""
import csv, json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]
INST = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000",
        "blobs3_1000", "blobs3_5000", "blobs3_10000",
        "wine", "optdigits", "segmentation", "mnist"]
PAIR = {"random": "random", "k-means++": "kmeanspp"}


def q(v, p):
    return float(np.percentile(v, p))


def main():
    ours = list(csv.DictReader(open(os.path.join(ROOT, "results", "raw_runs.csv"))))
    sk = list(csv.DictReader(open(os.path.join(ROOT, "results", "sklearn_runs.csv"))))
    out = []
    for inst in INST:
        # best objective seen on this instance by any of our four rules
        best = min(float(r["inertia"]) for r in ours if r["instance"] == inst)
        for init, strat in PAIR.items():
            a = [float(r["inertia"]) for r in ours if r["instance"] == inst and r["strategy"] == strat]
            at = [float(r["time_ms"]) for r in ours if r["instance"] == inst and r["strategy"] == strat]
            b = [float(r["inertia"]) for r in sk if r["instance"] == inst and r["init"] == init]
            bt = [float(r["time_ms"]) for r in sk if r["instance"] == inst and r["init"] == init]
            if not b:
                continue
            out.append(dict(
                instance=inst, rule=strat,
                ours_median="%.4f" % np.median(a), ours_iqr="%.4f" % (q(a, 75) - q(a, 25)),
                ours_fail="%.3f" % (sum(1 for x in a if x > 1.01 * best) / len(a)),
                sk_median="%.4f" % np.median(b), sk_iqr="%.4f" % (q(b, 75) - q(b, 25)),
                sk_fail="%.3f" % (sum(1 for x in b if x > 1.01 * best) / len(b)),
                gap="%.5f" % (np.median(b) / np.median(a) - 1.0),
                ours_ms="%.2f" % np.median(at), sk_ms="%.2f" % np.median(bt),
                speed="%.2f" % (np.median(bt) / np.median(at))))
    os.makedirs(TAB, exist_ok=True)
    path = os.path.join(TAB, "table7_sklearn.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    for r in out:
        print("%-12s %-9s ours %12s (fail %s)  sklearn %12s (fail %s)  gap %7s  ours %8s ms  sk %9s ms  x%s"
              % (r["instance"], r["rule"], r["ours_median"], r["ours_fail"], r["sk_median"],
                 r["sk_fail"], r["gap"], r["ours_ms"], r["sk_ms"], r["speed"]))
    print("wrote", path)


if __name__ == "__main__":
    main()
