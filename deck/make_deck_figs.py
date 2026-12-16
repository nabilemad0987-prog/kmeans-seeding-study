# -*- coding: utf-8 -*-
"""Deck-sized versions of the paper figures: same data, same plotting code,
wider canvas, larger type, and the deck's own palette so the whole talk reads
as one system.

Nothing here changes a number: every value comes from the same results/tables
CSVs that scripts/analyze.py uses.

Palette (identical to build_deck_v2.py)
  ink #141C24  slate #5C6A76  ochre #B06E1B  teal #3E6E6A  oxblood #8E3528
  paper #F8F6F1  hairline #E4DED1
"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
OUT = os.path.join(ROOT, "deck", "hires")
os.makedirs(OUT, exist_ok=True)

DBL = "\u2016"
NAMES = {"firstk": "First-k", "random": "Random",
         "kmeanspp": "K-means++", "kmeanspar": "K-means" + DBL}
ORDER = ["firstk", "random", "kmeanspp", "kmeanspar"]
INST = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000", "blobs3_1000",
        "blobs3_5000", "blobs3_10000", "wine", "optdigits", "segmentation", "mnist"]

PAPER = "#F8F6F1"
INK = "#141C24"
SLATE = "#5C6A76"
OCHRE = "#B06E1B"
TEAL = "#3E6E6A"
OXBLOOD = "#8E3528"
HAIR = "#E4DED1"
SPINE = "#BFB7A7"

COLOR = {"firstk": SLATE, "random": OCHRE, "kmeanspp": TEAL, "kmeanspar": OXBLOOD}
INST_COLOR = [SLATE, OCHRE, TEAL, OXBLOOD]

plt.rcParams.update({
    "font.family": "Carlito",
    "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
    "figure.dpi": 200, "savefig.dpi": 220, "savefig.bbox": "tight",
    "axes.edgecolor": SPINE, "axes.linewidth": 0.8,
    "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": SLATE, "ytick.color": SLATE,
    "xtick.labelcolor": INK, "ytick.labelcolor": INK,
    "axes.grid": True, "grid.color": HAIR, "grid.linewidth": 0.7, "grid.alpha": 1.0,
    "legend.frameon": False, "legend.labelcolor": INK,
    "axes.spines.top": False, "axes.spines.right": False,
})


def tidy(ax):
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=10.5)


# ---------------------------------------------------------------- fig 2: failure rate
rows = list(csv.DictReader(open(os.path.join(TAB, "table1_main.csv"))))
fr = {(r["instance"], r["strategy"]): float(r["failure_rate"]) for r in rows}

plt.rcParams.update({"font.size": 11})
fig, ax = plt.subplots(figsize=(11.6, 3.5))
width = .2
x = np.arange(len(INST))
for i, s in enumerate(ORDER):
    v = [fr[(inst, s)] for inst in INST]
    ax.bar(x + (i - 1.5) * width, v, width, label=NAMES[s],
           color=COLOR[s], edgecolor="none", zorder=3)
ax.set_xticks(x)
ax.set_xticklabels(INST, rotation=26, ha="right", fontsize=10.5)
ax.set_ylabel("failure rate (runs >1% above best)", fontsize=11)
ax.set_ylim(0, 1.05)
ax.set_yticks([0, .2, .4, .6, .8, 1.0])
tidy(ax)
ax.legend(ncol=4, fontsize=11, loc="lower center", bbox_to_anchor=(0.5, 1.02),
          handlelength=1.3, columnspacing=2.4)
fig.savefig(os.path.join(OUT, "deck_fig2.png"))
plt.close(fig)

# ---------------------------------------------------------------- fig 3: scaling
sc = [r for r in csv.DictReader(open(os.path.join(ROOT, "results", "scaling_runs.csv")))]
plt.rcParams.update({"font.size": 11.5})
fig, ax = plt.subplots(figsize=(8.4, 4.0), constrained_layout=True)
for s in ORDER:
    pts = {}
    for r in sc:
        if r["strategy"] == s:
            pts.setdefault(int(r["n"]), []).append(float(r["time_ms"]))
    ns = sorted(pts)
    med = [float(np.median(pts[n])) for n in ns]
    ax.loglog(ns, med, "o-", label=NAMES[s], lw=1.9, ms=5,
              color=COLOR[s], markeredgecolor=PAPER, markeredgewidth=0.6)
nref = np.array(sorted({int(r["n"]) for r in sc}), dtype=float)
t0 = {int(r["n"]): [] for r in sc}
for r in sc:
    if r["strategy"] == "kmeanspp":
        t0[int(r["n"])].append(float(r["time_ms"]))
base = float(np.median(t0[int(nref[0])]))
ax.loglog(nref, base * (nref / nref[0]), "--", lw=1.2, color=SLATE, alpha=.85,
          label="theory: slope 1 (O(n k d I))")
ax.set_xlabel("n (points)", fontsize=11.5)
ax.set_ylabel("median wall-clock per run (ms)", fontsize=11.5)
tidy(ax)
ax.legend(fontsize=10, loc="upper left")
fig.savefig(os.path.join(OUT, "deck_fig3.png"))
plt.close(fig)

# ---------------------------------------------------------------- fig 4: ablation
ab = [r for r in csv.DictReader(open(os.path.join(ROOT, "results", "ablation_runs.csv")))]
plt.rcParams.update({"font.size": 11})
fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.9), constrained_layout=True)
for c, inst in zip(INST_COLOR, ["iris", "blobs4_10000", "wine", "optdigits"]):
    d = [r for r in ab if r["instance"] == inst and r["strategy"] == "kmeanspp"]
    per = {}
    for r in d:
        per.setdefault(int(r["trials"]), []).append(float(r["inertia"]))
    ts = sorted(per)
    m = [float(np.median(per[t])) for t in ts]
    mn = min(m)
    axes[0].plot(ts, [v / mn for v in m], "o-", label=inst, ms=4.5, lw=1.9,
                 color=c, markeredgecolor=PAPER, markeredgewidth=0.6)

    d2 = [r for r in ab if r["instance"] == inst and r["strategy"] == "kmeanspar"]
    k = int(float(d2[0]["k"]))
    per2 = {}
    for r in d2:
        per2.setdefault((int(float(r["l"])), int(r["rounds"])), []).append(float(r["inertia"]))
    keys = sorted(per2)
    vals = [float(np.median(per2[kk])) for kk in keys]
    mn2 = min(vals)
    xs = [f"l={l // k}k,r={r}" for (l, r) in keys]
    axes[1].plot(range(len(xs)), [v / mn2 for v in vals], "o-", label=inst, ms=4.5, lw=1.9,
                 color=c, markeredgecolor=PAPER, markeredgewidth=0.6)
    axes[1].set_xticks(range(len(xs)))
    axes[1].set_xticklabels(xs, rotation=45, fontsize=8.5, ha="right")

axes[0].set_xlabel("K-means++ greedy trials", fontsize=11)
axes[0].set_ylabel("median inertia / best setting", fontsize=11)
axes[1].set_ylabel("median inertia / best setting", fontsize=11)
axes[0].set_title("K-means++: greedy trials", fontsize=11.5, color=INK)
axes[1].set_title("K-means" + DBL + ": oversampling l and rounds", fontsize=11.5, color=INK)
for ax in axes:
    tidy(ax)
axes[0].legend(fontsize=9)
fig.savefig(os.path.join(OUT, "deck_fig4.png"))
plt.close(fig)

print("wrote deck figures to", OUT)
