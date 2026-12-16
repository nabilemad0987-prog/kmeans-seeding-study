# -*- coding: utf-8 -*-
"""Tune on a training set of instances, then report on held-out instances.

Part A  choose the K-means++ greedy-trial count and the K-means|| (l, rounds) pair
        on the training instances only, using the 20-seed ablation runs.
Part B  run the default and the tuned setting on the held-out instances, 40 matched
        seeds each, one warm-up run per (instance, setting) discarded.
Part C  report per-instance medians for default and tuned, the ratio, the time cost
        and a paired Wilcoxon p, and say whether the training choice transfers.

Training instances : iris, blobs4_10000, wine, optdigits   (the ablation instances)
Held-out instances : blobs4_1000, blobs4_5000, blobs3_1000, blobs3_5000,
                     blobs3_10000, segmentation, mnist

usage: python3 scripts/tuning.py runs [--budget SECONDS]   (resumable)
       python3 scripts/tuning.py analyze
"""
import argparse, csv, json, os, subprocess, sys, time
import numpy as np
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin_kmeans")
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]
ABL = os.path.join(ROOT, "results", "ablation_runs.csv")
RUNS = os.path.join(ROOT, "results", "tuning_runs.csv")
TAB = os.path.join(ROOT, "results", "tables", "table6_tuning.csv")

TRAIN = ["iris", "blobs4_10000", "wine", "optdigits"]
HELD = ["blobs4_1000", "blobs4_5000", "blobs3_1000", "blobs3_5000",
        "blobs3_10000", "segmentation", "mnist"]
PP_TRIALS = [1, 2, 4, 8]
PAR = [(1, 2), (1, 6), (2, 2), (2, 6), (4, 2), (4, 6)]
SEEDS = 40
COLS = ["instance", "n", "d", "k", "strategy", "trials", "l", "rounds", "seed",
        "candidates", "inertia", "iters", "empty", "time_ms", "maxrss_kb", "sizes", "sse"]


def med(v):
    return float(np.median(v))


def choose_settings():
    rows = list(csv.DictReader(open(ABL)))
    # ---- K-means++ trials
    scores = {}
    for t in PP_TRIALS:
        per_inst = {}
        for inst in TRAIN:
            v = [float(r["inertia"]) for r in rows
                 if r["instance"] == inst and r["strategy"] == "kmeanspp" and int(r["trials"]) == t]
            per_inst[inst] = med(v)
        best = {inst: min(med([float(r["inertia"]) for r in rows
                               if r["instance"] == inst and r["strategy"] == "kmeanspp"
                               and int(r["trials"]) == tt]) for tt in PP_TRIALS) for inst in TRAIN}
        scores[t] = float(np.exp(np.mean([np.log(per_inst[i] / best[i]) for i in TRAIN])))
    t_star = min(scores, key=scores.get)
    # ---- K-means|| (l/k, rounds)
    pscores = {}
    for (lmul, rounds) in PAR:
        per_inst, best = {}, {}
        for inst in TRAIN:
            k = int(MAN[inst]["k"])
            v = [float(r["inertia"]) for r in rows
                 if r["instance"] == inst and r["strategy"] == "kmeanspar"
                 and int(r["l"]) == lmul * k and int(r["rounds"]) == rounds]
            per_inst[inst] = med(v)
            best[inst] = min(med([float(r["inertia"]) for r in rows
                                  if r["instance"] == inst and r["strategy"] == "kmeanspar"
                                  and int(r["l"]) == lm * k and int(r["rounds"]) == rd])
                             for (lm, rd) in PAR)
        pscores[(lmul, rounds)] = float(np.exp(np.mean([np.log(per_inst[i] / best[i]) for i in TRAIN])))
    par_star = min(pscores, key=pscores.get)
    return t_star, par_star, scores, pscores


def configs(t_star, par_star):
    return [("kmeanspp", 1, 0, 0),               # default: greedy trials = 1
            ("kmeanspp", t_star, 0, 0),          # tuned
            ("kmeanspar", 1, 0, 0),              # default: l = 2k, canonical rounds
            ("kmeanspar", 1, par_star[0], par_star[1])]  # tuned


def run(inst, strat, trials, lmul, rounds, seed):
    m = MAN[inst]
    cmd = [BIN, "--data", os.path.join(ROOT, "data", m["file"]),
           "--n", str(m["n"]), "--d", str(m["d"]), "--k", str(m["k"]),
           "--strategy", strat, "--seed", str(seed),
           "--trials", str(trials), "--rounds", str(rounds)]
    if lmul:
        cmd += ["--l", str(lmul * int(m["k"]))]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    row = dict(instance=inst, n=m["n"], d=m["d"], k=m["k"], strategy=strat,
               trials=trials, l=(lmul * int(m["k"]) if lmul else 2 * int(m["k"])),
               rounds=rounds, seed=seed, candidates=j["candidates"],
               inertia="%.6f" % j["inertia"], iters=j["iters"], empty=j["empty"],
               time_ms="%.4f" % j["time_ms"], maxrss_kb=j["maxrss_kb"],
               sizes=";".join(str(x) for x in j["sizes"]),
               sse=";".join("%.4f" % x for x in j["sse"]))
    return row


def do_runs(budget):
    t_star, par_star, _, _ = choose_settings()
    done = set()
    if os.path.exists(RUNS):
        for r in csv.DictReader(open(RUNS)):
            done.add((r["instance"], r["strategy"], int(r["trials"]), int(r["l"]), int(r["rounds"]), int(r["seed"])))
    rows = list(csv.DictReader(open(RUNS))) if os.path.exists(RUNS) else []
    t0 = time.time()
    warmed = set()
    for inst in HELD:
        k = int(MAN[inst]["k"])
        for (strat, trials, lmul, rounds) in configs(t_star, par_star):
            lval = lmul * k if lmul else 2 * k
            key = (inst, strat, trials, lval, rounds)
            if key not in warmed:
                run(inst, strat, trials, lmul, rounds, 987654)
                warmed.add(key)
            for seed in range(SEEDS):
                if key + (seed,) in done:
                    continue
                rows.append(run(inst, strat, trials, lmul, rounds, seed))
                if time.time() - t0 > budget:
                    write(rows)
                    print("budget reached; rows now", len(rows), "remaining", remaining(rows, t_star, par_star))
                    return
    write(rows)
    print("all runs complete:", len(rows), "rows")


def remaining(rows, t_star, par_star):
    have = {(r["instance"], r["strategy"], int(r["trials"]), int(r["l"]), int(r["rounds"]), int(r["seed"])) for r in rows}
    n = 0
    for inst in HELD:
        k = int(MAN[inst]["k"])
        for (strat, trials, lmul, rounds) in configs(t_star, par_star):
            lval = lmul * k if lmul else 2 * k
            for seed in range(SEEDS):
                if (inst, strat, trials, lval, rounds, seed) not in have:
                    n += 1
    return n


def write(rows):
    with open(RUNS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})


def analyze():
    t_star, par_star, scores, pscores = choose_settings()
    print("K-means++ trials score (lower better):", {k: round(v, 6) for k, v in sorted(scores.items())})
    print("chosen trials:", t_star)
    print("K-means|| (l/k, rounds) score:", {k: round(v, 6) for k, v in sorted(pscores.items())})
    print("chosen (l/k, rounds):", par_star)
    rows = list(csv.DictReader(open(RUNS)))
    ours_all = list(csv.DictReader(open(os.path.join(ROOT, "results", "raw_runs.csv"))))
    out = []
    for inst in HELD:
        k = int(MAN[inst]["k"])
        for strat in ("kmeanspp", "kmeanspar"):
            if strat == "kmeanspp":
                d = [r for r in rows if r["instance"] == inst and r["strategy"] == strat and int(r["trials"]) == 1]
                t = [r for r in rows if r["instance"] == inst and r["strategy"] == strat and int(r["trials"]) == t_star]
                dname, tname = "trials=1", "trials=%d" % t_star
            else:
                d = [r for r in rows if r["instance"] == inst and r["strategy"] == strat
                     and int(r["l"]) == 2 * k and int(r["rounds"]) == 0]
                t = [r for r in rows if r["instance"] == inst and r["strategy"] == strat
                     and int(r["l"]) == par_star[0] * k and int(r["rounds"]) == par_star[1]]
                dname = "l=2k, canonical rounds"
                tname = "l=%dk, rounds=%d" % (par_star[0], par_star[1])
            dv = {int(r["seed"]): float(r["inertia"]) for r in d}
            tv = {int(r["seed"]): float(r["inertia"]) for r in t}
            seeds = sorted(set(dv) & set(tv))
            if len(seeds) < 5:
                continue
            a = np.array([dv[s] for s in seeds]); b = np.array([tv[s] for s in seeds])
            try:
                p = float(wilcoxon(a, b).pvalue)
            except Exception:
                p = float("nan")
            best = min(float(r["inertia"]) for r in ours_all if r["instance"] == inst)
            fd = sum(1 for s2 in seeds if dv[s2] > 1.01 * best) / len(seeds)
            ft = sum(1 for s2 in seeds if tv[s2] > 1.01 * best) / len(seeds)
            out.append(dict(instance=inst, strategy=strat, default=dname, tuned=tname,
                            fail_default="%.3f" % fd, fail_tuned="%.3f" % ft,
                            median_default="%.4f" % med(a), median_tuned="%.4f" % med(b),
                            ratio="%.5f" % (med(b) / med(a)),
                            time_default_ms="%.3f" % med([float(r["time_ms"]) for r in d]),
                            time_tuned_ms="%.3f" % med([float(r["time_ms"]) for r in t]),
                            wilcoxon_p="%.4g" % p))
    os.makedirs(os.path.dirname(TAB), exist_ok=True)
    with open(TAB, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    for r in out:
        print("%-12s %-10s %-22s -> %-18s median %12s -> %12s  ratio %s  p %s" %
              (r["instance"], r["strategy"], r["default"], r["tuned"],
               r["median_default"], r["median_tuned"], r["ratio"], r["wilcoxon_p"]))
    print("wrote", TAB)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["runs", "analyze"])
    ap.add_argument("--budget", type=float, default=80.0)
    a = ap.parse_args()
    if a.mode == "runs":
        do_runs(a.budget)
    else:
        analyze()
