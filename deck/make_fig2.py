# -*- coding: utf-8 -*-
"""Deck copy of the failure-rate figure: legend above the axes so no bar is covered."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {"firstk": "First-k", "random": "Random", "kmeanspp": "K-means++", "kmeanspar": "K-means||"}
ORDER = ["firstk", "random", "kmeanspp", "kmeanspar"]
INST = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000", "blobs3_1000",
        "blobs3_5000", "blobs3_10000", "wine", "optdigits", "segmentation", "mnist"]

rows = list(csv.DictReader(open(os.path.join(ROOT, "results", "tables", "table1_main.csv"))))
fr = {(r["instance"], r["strategy"]): float(r["failure_rate"]) for r in rows}

plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": .3,
                     "figure.dpi": 160, "savefig.bbox": "tight"})
fig, ax = plt.subplots(figsize=(7.4, 3.6))
width = .2
x = np.arange(len(INST))
for i, s in enumerate(ORDER):
    v = [fr[(inst, s)] for inst in INST]
    ax.bar(x + (i - 1.5) * width, v, width, label=NAMES[s])
ax.set_xticks(x); ax.set_xticklabels(INST, rotation=32, ha="right", fontsize=8.5)
ax.set_ylabel("failure rate (runs >1% above best)")
ax.set_ylim(0, 1.0)
ax.set_title("How often each strategy misses the best basin, 40 seeds per cell", pad=26)
ax.legend(ncol=4, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.005),
          frameon=False, handlelength=1.2, columnspacing=1.6)
out = os.path.join(ROOT, "deck", "fig2_failure_rate_deck.png")
fig.savefig(out); plt.close(fig)
print("wrote", out)
