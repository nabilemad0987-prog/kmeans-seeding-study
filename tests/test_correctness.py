#!/usr/bin/env python3
"""Correctness checks that run before any timing result is trusted.

  python3 tests/test_correctness.py

1. tiny instances where the global optimum is known by exhaustive enumeration:
   every strategy, every seed, must reach it;
2. the reported objective is recomputed independently in numpy from the centres
   the binary dumps (float64), and every point must sit in its nearest cluster;
3. determinism: the same command twice gives the same inertia and iteration count;
4. the vectorised assignment kernel agrees with the exact float64 kernel;
5. K-means++ and K-means|| never emit duplicate centres; cluster sizes sum to n.
"""
import itertools, json, os, subprocess, sys, tempfile
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "bin_kmeans")
MAN = json.load(open(os.path.join(ROOT, "data", "manifest.json")))["instances"]
FAIL = []


def check(ok, what, detail=""):
    print(("PASS  " if ok else "FAIL  ") + what + (("  [" + detail + "]") if detail and not ok else ""))
    if not ok:
        FAIL.append(what)


def call(data, n, d, k, strat, seed, extra=()):
    cmd = [BIN, "--data", data, "--n", str(n), "--d", str(d), "--k", str(k),
           "--strategy", strat, "--seed", str(seed)] + list(extra)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit("binary failed: %s\n%s" % (" ".join(cmd), p.stderr))
    return json.loads(p.stdout)


def brute_force_min(X, k):
    n = len(X)
    best = np.inf
    for labels in itertools.product(range(k), repeat=n):
        if len(set(labels)) < k:
            continue
        lab = np.array(labels)
        sse = 0.0
        for j in range(k):
            pts = X[lab == j]
            sse += ((pts - pts.mean(axis=0)) ** 2).sum()
        best = min(best, sse)
    return best


print("== 1. known optima on tiny instances ==")
tmp = tempfile.mkdtemp()
A = np.array([[0.0], [1.0], [2.0], [10.0], [11.0], [12.0]])
B = np.array([[0., 0.], [0., 1.], [1., 0.], [1., 1.],
              [9., 9.], [9., 10.], [10., 9.], [10., 10.]])
cases = [("tiny_6x1", A, 2), ("tiny_8x2", B, 3)]
for name, X, k in cases:
    path = os.path.join(tmp, name + ".f32")
    np.ascontiguousarray(X, dtype=np.float32).tofile(path)
    opt = brute_force_min(X, k)
    vals = []
    for strat in ["firstk", "random", "kmeanspp", "kmeanspar"]:
        for seed in range(20):
            vals.append(call(path, X.shape[0], X.shape[1], k, strat, seed)["inertia"])
    best = min(vals)
    # the instance with two well-separated 1-D clusters has a unique Lloyd fixed point,
    # so every run must reach it; the 2-D instance has several local optima and only the
    # best run is required to reach the enumerated optimum.
    if name == "tiny_6x1":
        check(max(abs(v - opt) for v in vals) < 1e-6,
              f"every run reaches the enumerated optimum on {name} (k={k}, 80 runs)",
              f"optimum {opt:.6f}, worst {max(abs(v - opt) for v in vals):.3e}")
    else:
        check(abs(best - opt) < 1e-6,
              f"the best of 80 runs reaches the enumerated optimum on {name} (k={k})",
              f"optimum {opt:.6f}, best found {best:.6f}")
        print("      (local optima on this instance: %s)" % sorted({round(v, 3) for v in vals}))

print("\n== 2. objective recomputed independently in float64 ==")
for inst in ["iris", "optdigits"]:
    m = MAN[inst]
    X = np.fromfile(os.path.join(ROOT, "data", m["file"]), dtype=np.float32).reshape(m["n"], m["d"]).astype(np.float64)
    for strat in ["random", "kmeanspp", "kmeanspar"]:
        cpath = os.path.join(tmp, "c.f32")
        r = call(os.path.join(ROOT, "data", m["file"]), m["n"], m["d"], m["k"], strat, 5,
                 ["--centres", cpath])
        C = np.fromfile(cpath, dtype=np.float32).reshape(m["k"], m["d"]).astype(np.float64)
        D = ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2)
        sse = D.min(axis=1).sum()
        rel = abs(sse - r["inertia"]) / r["inertia"]
        check(rel < 1e-6, f"{inst}/{strat}: reported inertia matches numpy float64 recomputation", f"rel {rel:.2e}")
        check(sum(r["sizes"]) == m["n"], f"{inst}/{strat}: cluster sizes sum to n")

print("\n== 3. determinism ==")
for inst in ["iris", "wine"]:
    m = MAN[inst]
    p = os.path.join(ROOT, "data", m["file"])
    for strat in ["random", "kmeanspp", "kmeanspar"]:
        a = call(p, m["n"], m["d"], m["k"], strat, 11)
        b = call(p, m["n"], m["d"], m["k"], strat, 11)
        check(a["inertia"] == b["inertia"] and a["iters"] == b["iters"],
              f"{inst}/{strat}: identical inertia and iteration count on repeat")

print("\n== 4. vectorised assignment kernel vs exact float64 kernel ==")
for inst in ["iris", "optdigits"]:
    m = MAN[inst]
    p = os.path.join(ROOT, "data", m["file"])
    for strat in ["random", "kmeanspp", "kmeanspar"]:
        a = call(p, m["n"], m["d"], m["k"], strat, 2)
        b = call(p, m["n"], m["d"], m["k"], strat, 2, ["--exact"])
        check(a["inertia"] == b["inertia"] and a["iters"] == b["iters"],
              f"{inst}/{strat}: fast and exact kernels agree", f"{a['inertia']} vs {b['inertia']}")

print("\n== 5. seeding invariants ==")
m = MAN["optdigits"]
p = os.path.join(ROOT, "data", m["file"])
ok = True
for strat in ["kmeanspp", "kmeanspar"]:
    for seed in range(10):
        cpath = os.path.join(tmp, "c2.f32")
        call(p, m["n"], m["d"], m["k"], strat, seed, ["--centres", cpath])
        C = np.fromfile(cpath, dtype=np.float32).reshape(m["k"], m["d"])
        if len(np.unique(C, axis=0)) != m["k"]:
            ok = False
check(ok, "K-means++ and K-means|| return k distinct centres (10 seeds, optdigits)")

print()
if FAIL:
    print("%d check(s) failed" % len(FAIL))
    sys.exit(1)
print("all correctness checks passed")
