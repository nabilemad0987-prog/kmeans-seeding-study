#!/usr/bin/env python3
"""Turn results/*.csv into every table and figure in the paper.

  python3 scripts/analyze.py

Definitions used throughout (and stated in the paper):
  best            the lowest inertia observed on that instance by any strategy, any seed
  within 1%       a run whose inertia is at most 1.01 x best
  failure         a run whose inertia is more than 1.01 x best (it did not reach the
                  basin of the best solution found), reported as a rate over 40 seeds
  Q3 / IQR        the upper quartile, and Q3 - Q1, over the 40 seeds
Wilcoxon signed-rank is paired by seed (the streams are matched, so pair i is the
same base draw for every strategy) and Holm-corrected within each instance's family
of six pairwise comparisons; a second, stricter family covers all instances at once.
"""
import json, os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
FIG = os.path.join(ROOT, "results", "figures")
os.makedirs(TAB, exist_ok=True); os.makedirs(FIG, exist_ok=True)

NAMES = {"firstk": "First-k", "random": "Random", "kmeanspp": "K-means++", "kmeanspar": "K-means||"}
ORDER = ["firstk", "random", "kmeanspp", "kmeanspar"]
INST_ORDER = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000",
              "blobs3_1000", "blobs3_5000", "blobs3_10000",
              "wine", "optdigits", "segmentation", "mnist"]


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * p[idx]
        running = max(running, val)
        adj[idx] = min(1.0, running)
    return adj


def main():
    df = pd.read_csv(os.path.join(ROOT, "results", "raw_runs.csv"))
    df["strategy"] = pd.Categorical(df["strategy"], ORDER, ordered=True)
    df = df.sort_values(["instance", "strategy", "seed"])
    assert df.groupby(["instance", "strategy"], observed=True).size().min() == 40, "expected 40 seeds per cell"

    # ---------------------------------------------------------------- table 1
    rows = []
    for inst in INST_ORDER:
        d = df[df.instance == inst]
        best = d.inertia.min()
        for s in ORDER:
            v = d[d.strategy == s].inertia.values
            q1, q3 = np.percentile(v, [25, 75])
            rows.append(dict(
                instance=inst, n=int(d.n.iloc[0]), d=int(d.d.iloc[0]), k=int(d.k.iloc[0]),
                strategy=s, method=NAMES[s], runs=len(v),
                median=np.median(v), q1=q1, q3=q3, iqr=q3 - q1,
                min=v.min(), max=v.max(),
                best=best, median_over_best=np.median(v) / best,
                within_1pct=float(np.mean(v <= 1.01 * best)),
                failure_rate=float(np.mean(v > 1.01 * best)),
                empty_rate=float(np.mean(d[d.strategy == s]["empty"].values > 0)),
                median_ms=float(np.median(d[d.strategy == s].time_ms.values)),
                median_iters=float(np.median(d[d.strategy == s].iters.values)),
                max_rss_kb=int(d[d.strategy == s].maxrss_kb.max()),
            ))
    t1 = pd.DataFrame(rows)
    t1.to_csv(os.path.join(TAB, "table1_main.csv"), index=False)

    # ---------------------------------------------------------------- table 2
    rows = []
    for inst in INST_ORDER:
        d = df[df.instance == inst]
        for i in range(len(ORDER)):
            for j in range(i + 1, len(ORDER)):
                a = d[d.strategy == ORDER[i]].set_index("seed").inertia
                b = d[d.strategy == ORDER[j]].set_index("seed").inertia
                a, b = a.align(b)
                diff = a.values - b.values
                nz = np.count_nonzero(diff)
                if nz < 5:
                    stat, p = float("nan"), 1.0
                else:
                    stat, p = stats.wilcoxon(a.values, b.values, zero_method="wilcox")
                rows.append(dict(instance=inst, a=ORDER[i], b=ORDER[j],
                                  n_pairs=len(a), n_nonzero=nz,
                                  median_diff=float(np.median(diff)),
                                  W=stat, p_raw=p))
    t2 = pd.DataFrame(rows)
    t2["p_holm_instance"] = np.nan
    for inst in INST_ORDER:
        m = t2.instance == inst
        t2.loc[m, "p_holm_instance"] = holm(t2.loc[m, "p_raw"].values)
    t2["p_holm_all"] = holm(t2["p_raw"].values)
    t2["significant_5pct"] = t2["p_holm_instance"] < 0.05
    t2.to_csv(os.path.join(TAB, "table2_wilcoxon.csv"), index=False)

    # ---------------------------------------------------------------- table 3 (ablation)
    ab = pd.read_csv(os.path.join(ROOT, "results", "ablation_runs.csv"))
    rows = []
    for inst in ["iris", "blobs4_10000", "wine", "optdigits"]:
        d = ab[ab.instance == inst]
        best = d.inertia.min()
        for trials in [1, 2, 4, 8]:
            v = d[(d.strategy == "kmeanspp") & (d.trials == trials)].inertia.values
            if len(v) == 0:
                continue
            rows.append(dict(instance=inst, family="kmeans++ trials", setting=f"trials={trials}",
                             runs=len(v), median=float(np.median(v)), q3=float(np.percentile(v, 75)),
                             within_1pct=float(np.mean(v <= 1.01 * best)),
                             median_ms=float(np.median(d[(d.strategy == "kmeanspp") & (d.trials == trials)].time_ms.values))))
        k = int(d.k.iloc[0])
        for lmul in [1, 2, 4]:
            for rounds in [2, 6]:
                sel = d[(d.strategy == "kmeanspar") & (d.l == lmul * k) & (d.rounds == rounds)]
                v = sel.inertia.values
                rows.append(dict(instance=inst, family="kmeans|| l and rounds",
                                 setting=f"l={lmul}k rounds={rounds}", runs=len(v),
                                 median=float(np.median(v)), q3=float(np.percentile(v, 75)),
                                 within_1pct=float(np.mean(v <= 1.01 * best)),
                                 median_ms=float(np.median(sel.time_ms.values))))
    t3 = pd.DataFrame(rows)
    t3.to_csv(os.path.join(TAB, "table3_ablation.csv"), index=False)

    # ---------------------------------------------------------------- table 4 (scaling)
    sc = pd.read_csv(os.path.join(ROOT, "results", "scaling_runs.csv"))
    rows = []
    for s in ORDER:
        d = sc[sc.strategy == s].groupby("n").agg(
            n=("n", "first"), median_ms=("time_ms", "median"),
            median_iters=("iters", "median"), d=("d", "first"), k=("k", "first")).reset_index(drop=True)
        x = np.log(d.n.values.astype(float)); y = np.log(d.median_ms.values)
        slope, intercept, r, p, se = stats.linregress(x, y)
        work = d.n.values * d.d.values * d.k.values * d.median_iters.values
        rows.append(dict(strategy=s, method=NAMES[s], slope=slope, slope_se=se, r2=r ** 2,
                         theoretical_slope=1.0,
                         ns_per_point_centre_dim_iter=float(np.median(d.median_ms.values * 1e6 / work))))
        d.to_csv(os.path.join(TAB, f"table4_scaling_{s}.csv"), index=False)
    t4 = pd.DataFrame(rows)
    t4.to_csv(os.path.join(TAB, "table4_scaling.csv"), index=False)

    # ---------------------------------------------------------------- instance analysis
    ana = {}
    for inst in INST_ORDER:
        d = df[df.instance == inst]
        best = d.inertia.min()
        med = {s: float(np.median(d[d.strategy == s].inertia.values)) for s in ORDER}
        worst_run = d.loc[d.inertia.idxmax()]
        wins = {s: int(np.sum(d[d.strategy == s].inertia.values <= best + 1e-9)) for s in ORDER}
        ana[inst] = dict(best=best, median=med,
                         winner=min(med, key=med.get), loser=max(med, key=med.get),
                         spread=med[max(med, key=med.get)] / med[min(med, key=med.get)],
                         worst_strategy=worst_run.strategy, worst_seed=int(worst_run.seed),
                         worst_inertia=float(worst_run.inertia),
                         worst_over_best=float(worst_run.inertia / best),
                         exact_best_wins=wins,
                         best_time_ms=float(d[d.inertia <= best + 1e-9].time_ms.min()))
    json.dump(ana, open(os.path.join(TAB, "instance_analysis.json"), "w"), indent=2)

    # ---------------------------------------------------------------- figures
    plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .3,
                         "figure.dpi": 160, "savefig.bbox": "tight"})
    # fig 1: objective relative to best, per instance
    YMAX = 1.12
    ncol = 4
    nrow = (len(INST_ORDER) + ncol - 1) // ncol
    fig, axes = plt.subplots(nrow, ncol, figsize=(13, 2.9 * nrow), constrained_layout=True)
    for ax in axes.ravel()[len(INST_ORDER):]:
        ax.axis("off")
    for ax, inst in zip(axes.ravel(), INST_ORDER):
        d = df[df.instance == inst]
        best = d.inertia.min()
        data = [d[d.strategy == s].inertia.values / best for s in ORDER]
        bp = ax.boxplot(data, labels=[NAMES[s] for s in ORDER], showfliers=False,
                        patch_artist=True, widths=.62)
        for patch in bp["boxes"]:
            patch.set_facecolor("#cfe0f3"); patch.set_edgecolor("#3b6ea5")
        for med in bp["medians"]:
            med.set_color("#12355b"); med.set_linewidth(1.4)
        # runs above the axis limit are shown as triangles on the top edge, never hidden
        for i, v in enumerate(data, start=1):
            above = v[v > YMAX]
            if above.size:
                ax.plot([i] * above.size, [YMAX * 0.995] * above.size, "v",
                        color="#a33", ms=3.2, clip_on=False)
        ax.set_ylim(0.995, YMAX)
        ax.set_title(f"{inst}  n={int(d.n.iloc[0])}, k={int(d.k.iloc[0])}", fontsize=9)
        ax.set_xticks(range(1, len(ORDER) + 1))
        ax.set_xticklabels(["First-k", "Random", "K++", "K||"], fontsize=8)
        ax.text(0.03, 0.93, "max x%.2f" % max(v.max() for v in data),
                transform=ax.transAxes, fontsize=7.5, color="#444",
                bbox=dict(facecolor="white", alpha=.85, edgecolor="none", pad=1.2))
        if inst in ("iris", "wine", "optdigits", "mnist"):
            ax.set_ylabel("inertia / best run")
    fig.suptitle("Final objective over 40 matched seeds, relative to the best run on each instance "
                 "(triangles: runs above 1.12, see the max in each panel)", fontsize=10)
    fig.savefig(os.path.join(FIG, "fig1_objective_relative.png")); plt.close(fig)

    # fig 2: failure rate and within-1% rate
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    width = .2
    x = np.arange(len(INST_ORDER))
    for i, s in enumerate(ORDER):
        v = [t1[(t1.instance == inst) & (t1.strategy == s)].failure_rate.iloc[0] for inst in INST_ORDER]
        ax.bar(x + (i - 1.5) * width, v, width, label=NAMES[s])
    ax.set_xticks(x); ax.set_xticklabels(INST_ORDER, rotation=20)
    ax.set_ylabel("failure rate (runs >1% above best)")
    ax.set_title("How often each strategy misses the best basin, 40 seeds per cell")
    ax.legend(ncol=4, fontsize=8)
    fig.savefig(os.path.join(FIG, "fig2_failure_rate.png")); plt.close(fig)

    # fig 3: log-log time vs n
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for s in ORDER:
        d = sc[sc.strategy == s].groupby("n").time_ms.median()
        ax.loglog(d.index.values, d.values, "o-", label=NAMES[s], lw=1.5, ms=4)
    nref = np.array(sorted(sc.n.unique()), dtype=float)
    t0 = sc[sc.strategy == "kmeanspp"].groupby("n").time_ms.median()
    ax.loglog(nref, t0.loc[nref].values[0] * (nref / nref[0]), "k--", lw=1,
              label="theory: slope 1 (O(n k d I))")
    ax.set_xlabel("n (points)"); ax.set_ylabel("median wall-clock per run (ms)")
    ax.set_title("Scaling of one Lloyd run on 4-D blobs, k=3, 10 seeds")
    ax.legend(fontsize=8)
    fig.savefig(os.path.join(FIG, "fig3_scaling_loglog.png")); plt.close(fig)

    # fig 4: ablation
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
    for inst in ["iris", "blobs4_10000", "wine", "optdigits"]:
        d = ab[(ab.instance == inst) & (ab.strategy == "kmeanspp")]
        m = d.groupby("trials").inertia.median()
        axes[0].plot(m.index, m.values / m.values.min(), "o-", label=inst, ms=4)
        d2 = ab[(ab.instance == inst) & (ab.strategy == "kmeanspar")]
        lab = d2.groupby(["l", "rounds"]).inertia.median()
        k = int(d2.k.iloc[0])
        xs = [f"l={l//k}k,r={r}" for (l, r) in lab.index]
        axes[1].plot(range(len(xs)), lab.values / lab.values.min(), "o-", label=inst, ms=4)
        axes[1].set_xticks(range(len(xs))); axes[1].set_xticklabels(xs, rotation=45, fontsize=7)
    axes[0].set_xlabel("K-means++ greedy trials"); axes[0].set_ylabel("median inertia / best setting")
    axes[1].set_ylabel("median inertia / best setting")
    axes[0].set_title("K-means++: greedy trials"); axes[1].set_title("K-means||: oversampling l and rounds")
    axes[0].legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "fig4_ablation.png")); plt.close(fig)

    # ---------------------------------------------------------------- console summary
    pd.set_option("display.width", 200, "display.max_columns", 50)
    print("\n=== TABLE 1 (median / IQR / within 1% / failure) ===")
    print(t1[["instance", "strategy", "median", "q1", "q3", "iqr", "within_1pct",
              "failure_rate", "empty_rate", "median_ms"]].to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print("\n=== TABLE 2 (Wilcoxon, Holm within instance) ===")
    print(t2[["instance", "a", "b", "n_nonzero", "median_diff", "p_raw", "p_holm_instance",
              "significant_5pct"]].to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print("\n=== TABLE 3 (ablation) ===")
    print(t3.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print("\n=== TABLE 4 (scaling slope) ===")
    print(t4.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print("\n=== instance analysis ===")
    for k, v in ana.items():
        print(f"{k:14s} winner={v['winner']:9s} loser={v['loser']:9s} spread={v['spread']:.4f} "
              f"worst={v['worst_strategy']}@seed{v['worst_seed']} ({v['worst_over_best']:.3f}x best)")
    print("\nwrote", TAB, "and", FIG)


if __name__ == "__main__":
    main()
