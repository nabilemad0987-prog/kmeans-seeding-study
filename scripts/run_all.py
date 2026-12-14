#!/usr/bin/env python3
"""Experiment harness. Every number in the paper comes from this file's output.

  python3 scripts/run_all.py smoke      # Iris only, all four strategies, 40 seeds
  python3 scripts/run_all.py main       # the eight study instances, 4 x 40 runs each
  python3 scripts/run_all.py scaling    # time vs n for the log-log study
  python3 scripts/run_all.py ablation   # K-means++ greedy trials, K-means|| l and rounds
  python3 scripts/run_all.py all        # all of the above, in order

Each run is a fresh process, so the reported peak RSS is that run's own high-water
mark. A warm-up run per (instance, strategy) is executed and discarded before the
timed runs, so page-cache and branch-predictor effects do not favour later runs.
"""
import argparse, csv, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin_kmeans")
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]

MAIN = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000",
        "blobs3_1000", "blobs3_5000", "blobs3_10000",
        "wine", "optdigits", "segmentation", "mnist"]
SCALING = ["blobs3_1000", "scaling_2000", "blobs3_5000", "blobs3_10000",
           "scaling_20000", "scaling_40000"]
STRATS = ["firstk", "random", "kmeanspp", "kmeanspar"]
COLS = ["instance", "n", "d", "k", "strategy", "trials", "l", "rounds", "seed",
        "candidates", "inertia", "iters", "empty", "time_ms", "maxrss_kb", "sizes", "sse"]


def run(inst, strat, seed, trials=1, l=0, rounds=0):
    m = MAN[inst]
    cmd = [BIN, "--data", os.path.join(ROOT, "data", m["file"]),
           "--n", str(m["n"]), "--d", str(m["d"]), "--k", str(m["k"]),
           "--strategy", strat, "--seed", str(seed),
           "--trials", str(trials), "--l", str(l), "--rounds", str(rounds)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("run failed: %s\n%s" % (" ".join(cmd), p.stderr))
    r = json.loads(p.stdout)
    r["instance"] = inst
    r["sizes"] = ";".join(str(v) for v in r["sizes"])
    r["sse"] = ";".join("%.4f" % v for v in r["sse"])
    return r


def warmup(instances, strats):
    for inst in instances:
        for s in strats:
            run(inst, s, 987654)


def write(rows, path, append=False):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    mode = "a" if append else "w"
    with open(full, mode, newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        if not append:
            w.writeheader()
        for r in rows:
            w.writerow(r)
    print("wrote %s (%d runs)" % (path, len(rows)))


def do_main(seeds=40, only=None, s0=0, s1=None, append=False):
    rows, t0 = [], time.time()
    insts = [i for i in MAIN if (only is None or i == only)]
    for inst in insts:
        for s in STRATS:
            for seed in range(s0, s1 if s1 is not None else seeds):
                rows.append(run(inst, s, seed))
        best = min(r["inertia"] for r in rows if r["instance"] == inst)
        print("%-14s done, best inertia %.4f, %.0fs elapsed" % (inst, best, time.time() - t0))
        sys.stdout.flush()
    write(rows, "results/raw_runs.csv", append)


def do_scaling(seeds=10):
    rows = []
    for inst in SCALING:
        for s in STRATS:
            for seed in range(seeds):
                rows.append(run(inst, s, seed))
        print("%-14s scaling done" % inst); sys.stdout.flush()
    write(rows, "results/scaling_runs.csv")


def do_ablation(seeds=20):
    insts = ["iris", "blobs4_10000", "wine", "optdigits"]
    rows = []
    for inst in insts:
        k = MAN[inst]["k"]
        for trials in (1, 2, 4, 8):
            for seed in range(seeds):
                rows.append(run(inst, "kmeanspp", seed, trials=trials))
        for lmul in (1, 2, 4):
            for rounds in (2, 6):
                for seed in range(seeds):
                    rows.append(run(inst, "kmeanspar", seed, l=lmul * k, rounds=rounds))
        print("%-12s ablation done" % inst); sys.stdout.flush()
    write(rows, "results/ablation_runs.csv")


def do_smoke():
    rows = []
    for s in STRATS:
        for seed in range(40):
            rows.append(run("iris", s, seed))
    write(rows, "results/smoke_iris.csv")
    for s in STRATS:
        sub = [r for r in rows if r["strategy"] == s]
        obj = sorted(r["inertia"] for r in sub)
        med = obj[len(obj) // 2]
        print("%-10s median %.4f  min %.4f  max %.4f  iters %d-%d  median_ms %.2f"
              % (s, med, obj[0], obj[-1],
                 min(r["iters"] for r in sub), max(r["iters"] for r in sub),
                 sorted(r["time_ms"] for r in sub)[len(sub) // 2]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["smoke", "main", "scaling", "ablation", "all"])
    ap.add_argument("--seeds", type=int, default=0)
    ap.add_argument("--only", default=None, help="run one instance (main mode)")
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--seed-end", type=int, default=None)
    ap.add_argument("--append", action="store_true")
    a = ap.parse_args()
    if a.mode in ("main", "all"):
        warmup([a.only] if a.only else MAIN, STRATS)
        do_main(a.seeds or 40, a.only, a.seed_start, a.seed_end, a.append)
    if a.mode in ("scaling", "all"):
        do_scaling(a.seeds or 10)
    if a.mode in ("ablation", "all"):
        do_ablation(a.seeds or 20)
    if a.mode in ("smoke", "all"):
        do_smoke()
