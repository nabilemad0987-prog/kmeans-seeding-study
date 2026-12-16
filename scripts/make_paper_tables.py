# -*- coding: utf-8 -*-
"""Emit the two new paper tables as markdown, straight from the result CSVs."""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAB = os.path.join(ROOT, "results", "tables")
RULE = {"kmeanspp": "K-means++", "kmeanspar": "K-means" + "\\|\\|", "random": "Random"}
INST = ["blobs4_1000", "blobs4_5000", "blobs3_1000", "blobs3_5000",
        "blobs3_10000", "segmentation", "mnist"]


def fmt_p(p):
    p = float(p)
    if p < 1e-4:
        return "%.1e" % p
    return "%.3f" % p


def num(x, dp=1):
    x = float(x)
    return ("{:,.%df}" % dp).format(x) if abs(x) >= 1000 else ("%.*f" % (dp, x))


def pct(x):
    x = float(x) * 100.0
    return ("%d%%" % round(x)) if abs(x - round(x)) < 1e-9 else ("%.1f%%" % x)


def tuning():
    rows = list(csv.DictReader(open(os.path.join(TAB, "table6_tuning.csv"))))
    lines = ["| held-out instance | rule | median, default / tuned | failure, default / tuned | p |",
             "| --- | --- | --- | --- | --- |"]
    for inst in INST:
        for strat in ("kmeanspp", "kmeanspar"):
            r = next(x for x in rows if x["instance"] == inst and x["strategy"] == strat)
            d = r["default"].replace("canonical rounds", "canon.")
            lines.append("| `%s` | %s | %s / %s | %s / %s | %s |" % (
                inst, RULE[strat], num(r["median_default"]), num(r["median_tuned"]),
                pct(r["fail_default"]), pct(r["fail_tuned"]), fmt_p(r["wilcoxon_p"])))
    return "\n".join(lines)


def sklearn():
    rows = list(csv.DictReader(open(os.path.join(TAB, "table7_sklearn.csv"))))
    insts = ["iris", "blobs4_1000", "blobs4_5000", "blobs4_10000", "blobs3_1000",
             "blobs3_5000", "blobs3_10000", "wine", "optdigits", "segmentation", "mnist"]
    lines = ["| instance | rule | median, ours | median, sklearn | failure, ours | failure, sklearn |",
             "| --- | --- | --- | --- | --- | --- |"]
    for inst in insts:
        for strat in ("random", "kmeanspp"):
            r = next(x for x in rows if x["instance"] == inst and x["rule"] == strat)
            lines.append("| `%s` | %s | %s | %s | %s | %s |" % (
                inst, RULE[strat], num(r["ours_median"]), num(r["sk_median"]),
                pct(r["ours_fail"]), pct(r["sk_fail"])))
    return "\n".join(lines)


open(os.path.join(ROOT, "paper", "table_tuning.md"), "w").write(tuning() + "\n")
open(os.path.join(ROOT, "paper", "table_sklearn.md"), "w").write(sklearn() + "\n")
print(tuning())
print()
print(sklearn())
