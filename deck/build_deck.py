# -*- coding: utf-8 -*-
"""Build the 10-minute deck from the paper. Every number is copied from results/tables."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "results", "figures")
OUT = os.path.join(ROOT, "deck", "KMeans_Seeding_Deck.pptx")

NAVY = RGBColor(0x14, 0x2C, 0x4A)
INK = RGBColor(0x22, 0x2A, 0x33)
GRAY = RGBColor(0x5E, 0x6A, 0x77)
ACC = RGBColor(0xB5, 0x3A, 0x2E)      # accent for the reversal / warnings
OK = RGBColor(0x1F, 0x6F, 0x54)       # accent for wins
LIGHT = RGBColor(0xF2, 0xF4, 0xF7)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

W = prs.slide_width


def tx(slide, x, y, w, h, text, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
       italic=False, spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
        r.font.name = "Calibri"
    return box


def title(slide, text, kicker=None):
    if kicker:
        tx(slide, 0.9, 0.55, 11.5, 0.4, kicker.upper(), size=13, bold=True, color=GRAY)
    tx(slide, 0.9, 0.9, 11.6, 1.1, text, size=32, bold=True, color=NAVY)


def rule(slide, y=1.95):
    ln = slide.shapes.add_connector(1, Inches(0.9), Inches(y), Inches(12.43), Inches(y))
    ln.line.color.rgb = RGBColor(0xD5, 0xDA, 0xE1)
    ln.line.width = Pt(1)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def pic(slide, name, x, y, w):
    p = name if os.path.isabs(name) else os.path.join(FIG, name)
    return slide.shapes.add_picture(p, Inches(x), Inches(y), width=Inches(w))


def new():
    return prs.slides.add_slide(BLANK)


# 1 ---------------------------------------------------------------- title
s = new()
bg = s.shapes.add_shape(1, 0, 0, W, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tx(s, 0.9, 1.7, 11.4, 1.9, "When distance-aware seeding pays off,\nand when it reverses", size=44, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
tx(s, 0.9, 4.0, 11.4, 0.5, "A 2,800-run comparison of four K-means initialisation strategies", size=20, color=RGBColor(0xC9, 0xD3, 0xDE))
tx(s, 0.9, 5.1, 11.4, 1.2,
   "Nabil Emad  ·  Omar El-Kenany  ·  Somaya Hisham\nKafrelsheikh University, Faculty of Artificial Intelligence\nAlgorithms Course Project, supervised by Dr. Fatma Talaat",
   size=15, color=RGBColor(0xE6, 0xEC, 0xF2), spacing=1.25)
notes(s, "0:00-0:20  Open cold. One sentence: this project asks whether the clever seeding rules actually pay for themselves, and the answer turned out to depend on dimension. Do not read the slide.")

# 2 ---------------------------------------------------------------- question
s = new()
title(s, "The question, in one sentence")
rule(s)
tx(s, 0.9, 2.35, 11.4, 2.2,
   "On which instances does a distance-aware\nseeding rule lower the final objective,\nand on which does it lose to uniform\nrandom seeding?",
   size=28, color=INK, spacing=1.3)
tx(s, 0.9, 4.9, 11.4, 1.4,
   "K-means++ and K-means∥ sample centres with probability proportional to D².\nThe guarantee is about the expected potential, not about the objective one run returns.",
   size=17, color=GRAY, spacing=1.25)
notes(s, "0:20-0:50  State the question exactly as written. Then the tension: a guarantee in expectation is not a guarantee for the single run you actually get, and in high dimensions 'far apart' can mean 'an outlier'.")

# 3 ---------------------------------------------------------------- answer
s = new()
title(s, "The answer depends on dimension")
rule(s)
tx(s, 0.9, 2.2, 5.4, 0.5, "LOW AND MID DIMENSION", size=14, bold=True, color=OK)
tx(s, 0.9, 2.65, 5.4, 2.4,
   "Distance-aware seeding wins.\n\n60% → 15%\nfailure rate on our own\nsynthetic set at n = 1,000",
   size=19, color=INK, spacing=1.2)
tx(s, 6.9, 2.2, 5.6, 0.5, "784 DIMENSIONS", size=14, bold=True, color=ACC)
tx(s, 6.9, 2.65, 5.6, 2.4,
   "Uniform random wins.\n\n2.5% vs 70%\nfailure rate on MNIST,\nmedian 1.13% lower",
   size=19, color=INK, spacing=1.2)
tx(s, 0.9, 6.35, 11.4, 0.6, "Both results survive Holm correction over all 66 pairwise tests.", size=15, color=GRAY, italic=True)
notes(s, "0:50-1:30  The whole talk in one slide. Left: on our own instances the clever rule is clearly better. Right: at 784 dimensions it is clearly worse. If the audience remembers one slide, it is this one.")

# 4 ---------------------------------------------------------------- method
s = new()
title(s, "How it was measured")
rule(s)
cols = [
    ("4 seeding rules", "first-k, uniform random,\nK-means++, and canonical K-means∥\nwith its weighted reduction"),
    ("11 instances", "Iris, six synthetic sets,\nWine, optdigits, segmentation,\nMNIST (784-D)"),
    ("40 matched seeds", "same seed, same stream,\nsame starting point for\nevery rule: paired runs"),
    ("Failure rate", "share of runs more than 1%\nabove the best objective found,\nnot just the median"),
]
for i, (head, body) in enumerate(cols):
    x = 0.9 + i * 3.0
    tx(s, x, 2.35, 2.7, 0.5, head, size=16, bold=True, color=NAVY)
    tx(s, x, 2.95, 2.7, 1.9, body, size=13.5, color=INK, spacing=1.2)
tx(s, 0.9, 5.4, 11.4, 1.2,
   "One C++17 program, one Lloyd loop, one compiler, one flag set. 1,760 timed runs, plus 240 for scaling and 800 for the ablation.\nStatistics: Wilcoxon signed-rank on the 40 matched pairs, Holm-corrected across all 66 comparisons.",
   size=14.5, color=GRAY, spacing=1.3)
notes(s, "1:30-2:20  Emphasise matched streams: seed i is the same starting draw for every rule, so pairs are comparable. And emphasise the failure rate, because that is the statistic the median hides.")

# 5 ---------------------------------------------------------------- MNIST reversal
s = new()
title(s, "The reversal: MNIST, 784 dimensions, k = 10")
rule(s)
tx(s, 0.9, 2.2, 5.5, 3.4,
   "5,666,791\nuniform random\n\n5,731,762\nK-means++\n\n5,691,673\nK-means∥",
   size=20, color=INK, spacing=1.25)
tx(s, 6.9, 2.2, 5.5, 3.4,
   "median inertia, 40 seeds\n\n1.13% lower than K-means++\n\np = 7.5e-8 after Holm\n\nfailure rate 2.5% vs 70%",
   size=18, color=INK, spacing=1.25)
tx(s, 0.9, 5.75, 11.4, 1.1,
   "A D² sample lands on a sparse, faint or slanted image: a centre on an outlier attracts a small cluster\nand leaves the mass of the data to the remaining k−1 centres.",
   size=15, color=GRAY, spacing=1.3)
notes(s, "2:20-3:20  The headline. Say the three medians, then the failure rates, then the mechanism. The mechanism is the interesting part: it is not noise, it is what D² sampling does when the tail is far away.")

# 6 ---------------------------------------------------------------- figure 2
s = new()
title(s, "Where each rule fails")
rule(s)
_f2 = os.path.join(ROOT, "deck", "fig2_failure_rate_deck.png")
from PIL import Image as _Im
_w, _h = _Im.open(_f2).size
pic(s, _f2, 1.85, 1.95, min(10.6, (7.32 - 1.95) * _w / _h))
notes(s, "3:20-4:00  Point at the four bars that matter: random on the four-centre sets (45-60%), K-means++ on MNIST (70%), random on MNIST (2.5%). Left of centre the clever rules are shorter; on the right they are taller.")

# 7 ---------------------------------------------------------------- synthetic result
s = new()
title(s, "On our own instances, the clever rule wins")
rule(s)
tx(s, 0.9, 2.15, 11.4, 0.5, "Median inertia, 40 seeds  ·  failure rate in brackets", size=14, color=GRAY)
rows = [
    ("n = 1,000", "644.5  (60%)", "172.0  (15%)", "172.0  (12.5%)"),
    ("n = 5,000", "750.8  (45%)", "750.8  (12.5%)", "750.8  (2.5%)"),
    ("n = 10,000", "4,426.7  (52.5%)", "1,850.3  (30%)", "1,850.3  (17.5%)"),
]
hdr = ["four generating centres, k = 4", "random", "K-means++", "K-means∥"]
xs = [0.9, 5.0, 7.6, 10.2]
for j, h in enumerate(hdr):
    tx(s, xs[j], 2.75, 2.5, 0.4, h, size=13.5, bold=True, color=NAVY)
for i, r in enumerate(rows):
    y = 3.25 + i * 0.85
    for j, cell in enumerate(r):
        tx(s, xs[j], y, 2.6, 0.6, cell, size=16 if j else 14, color=INK if j else GRAY, bold=(j > 0))
tx(s, 0.9, 6.0, 11.4, 1.0,
   "random vs K-means++ at n = 1,000: 122.7, p = 0.010  ·  random vs K-means∥: 472.5, p = 0.0036\nAt n = 5,000 and 10,000 only K-means∥ stays ahead of random (p = 0.011 and 0.046).",
   size=14, color=GRAY, spacing=1.3)
notes(s, "4:00-5:00  The original story survives, with one correction: at the larger sizes K-means++ ties random in the median and only K-means∥ stays ahead. The failure rates are where the separation is clearest.")

# 8 ---------------------------------------------------------------- reproduction
s = new()
title(s, "Why the earlier run disagreed: centres and k")
rule(s)
tx(s, 0.9, 2.2, 5.6, 3.6,
   "Our earlier run: four centres, k = 4\n\n171.995 → 172.0\n750.844 → 750.8\n1,850.339 → 1,850.3\n4,427.111 → 4,426.7",
   size=18, color=INK, spacing=1.3)
tx(s, 7.0, 2.2, 5.4, 3.6,
   "The same code at three centres, k = 3\n\n159.4\n713.2\n3,192.0\n\nnone of which matches",
   size=18, color=ACC, spacing=1.3)
tx(s, 0.9, 5.9, 11.4, 1.0,
   "The generator call in the text did not pin the number of centres. With four, the synthetic table reproduces\nto three significant figures; the three-centre sets are kept in the repository as a labelled control.",
   size=14, color=GRAY, spacing=1.3)
notes(s, "5:00-5:40  Be honest here: the first rerun used three centres and did not reproduce the original table, which is how the mismatch was found. With four centres it reproduces to three significant figures.")

# 9 ---------------------------------------------------------------- mid-dim ties
s = new()
title(s, "Where the rules do not separate")
rule(s)
tx(s, 0.9, 2.2, 11.4, 0.5, "median inertia, 40 seeds", size=14, color=GRAY)
rows = [("optdigits  3,823 × 64, k = 10", "154,823", "154,503", "154,558", "155,582"),
        ("segmentation  2,310 × 19, k=7", "14,107.0", "13,661.1", "13,716.4", "14,774.8")]
hdr = ["", "random", "K-means++", "K-means∥", "first-k"]
xs = [0.9, 5.6, 7.8, 10.0, 11.6]
for j, h in enumerate(hdr):
    tx(s, xs[j], 2.7, 2.0, 0.4, h, size=13, bold=True, color=NAVY)
for i, r in enumerate(rows):
    y = 3.15 + i * 0.8
    for j, cell in enumerate(r):
        tx(s, xs[j], y, 2.4 if j == 0 else 2.0, 0.6, cell, size=13 if j == 0 else 14,
           color=GRAY if j == 0 else INK, bold=(j == 4))
tx(s, 0.9, 5.2, 11.4, 1.6,
   "Every Holm-adjusted p-value among the three seeded rules is 1 on both sets: no separation at all.\nfirst-k is significantly worse than K-means++ on both (p = 0.0049 and 4.2e-4), but not worse than random —\nwhich is why first-k is not the straw man it looks like.",
   size=14, color=GRAY, spacing=1.3)
notes(s, "5:40-6:20  This is the null result that is still a result: in the sixties and teens of dimensions, the choice of rule does not matter in the median. But first-k being worse than the seeded rules, and not worse than random, is itself informative.")

# 10 --------------------------------------------------------------- scaling
s = new()
title(s, "Scaling matches the O(n k d I) bound")
rule(s)
pic(s, "fig3_scaling_loglog.png", 0.8, 2.0, 6.6)
tx(s, 7.8, 2.2, 4.8, 3.6,
   "fitted log-log slope\n\n1.016 ± 0.056   K-means++\n1.061 ± 0.111   random\n1.071 ± 0.009   K-means∥\n1.508            first-k",
   size=15, color=INK, spacing=1.3)
tx(s, 7.8, 5.1, 4.8, 1.4, "Theory is 1. first-k leaves the line\nbecause its iteration count grows\nwith n, not its per-iteration cost.",
   size=13.5, color=GRAY, spacing=1.25)
notes(s, "6:20-7:00  The three seeded rules track the bound. first-k departs at 1.5, and the reason is iterations, not inner-loop cost: bad centres mean more passes before convergence.")

# 11 --------------------------------------------------------------- ablation
s = new()
title(s, "The cheap setting is the right setting")
rule(s)
pic(s, "fig4_ablation.png", 0.7, 2.05, 8.3)
tx(s, 9.3, 2.3, 3.4, 3.6,
   "greedy trials 1 → 8\n+1.4× cost\n\nl = 4k, 6 rounds\n+8× cost\n\nmedian moves by\nat most 1.5%",
   size=15, color=INK, spacing=1.3)
notes(s, "7:00-7:40  Neither knob buys anything: 1.5% at most, and only on optdigits. Cost rises 1.4x to 8x. Recommendation: leave both at their cheapest setting.")

# 12 --------------------------------------------------------------- failures
s = new()
title(s, "Three concrete failures")
rule(s)
items = [
    ("blobs4_1000, seed 1, random", "1,951.7 against 172.0 — 11.3× worse", "three centres inside one true cluster: sizes 750, 112, 70, 68"),
    ("blobs4_10000, seed 11, random", "10,181.6 against 1,850.3 — 5.5× worse", "one centre holds 5,000 points from two true clusters"),
    ("MNIST, seed 24, K-means++", "5,902,190 against 5,655,700 — 4.4% worse", "four centres spent on seven images: sizes 4, 1, 1, 1"),
]
for i, (head, big, why) in enumerate(items):
    y = 2.2 + i * 1.55
    tx(s, 0.9, y, 4.6, 0.5, head, size=15.5, bold=True, color=NAVY)
    tx(s, 5.6, y - 0.05, 3.6, 0.6, big.split(" — ")[0], size=17, color=ACC)
    tx(s, 9.3, y, 3.2, 0.9, why, size=12.5, color=GRAY, spacing=1.2)
tx(s, 0.9, 6.85, 11.4, 0.5, "In each case the mechanism is visible in the cluster sizes, not only in the objective.", size=13, color=GRAY, italic=True)
notes(s, "7:40-8:30  Three runs, read off the records. The first two are random seeding collapsing clusters into one centre. The third is the MNIST mechanism caught in the act: four centres spent on seven images.")

# 13 --------------------------------------------------------------- boundary
s = new()
title(s, "The boundary of the claim")
rule(s)
tx(s, 0.9, 2.25, 5.5, 3.9,
   "What this supports\n\n• four rules, eleven instances, one machine\n• failure rate as the deciding statistic\n• median alone hides the reversal",
   size=16, color=INK, spacing=1.35)
tx(s, 6.9, 2.25, 5.5, 3.9,
   "What it does not\n\n• timings are one shared vCPU: indicative only\n• peak RSS includes a 12 MB process floor\n• the blobs are easy; they separate only in the tail\n• no parallel implementation",
   size=16, color=GRAY, spacing=1.35)
notes(s, "8:30-9:20  Say plainly what the evidence covers. The objectives, failure rates and p-values are machine-independent; the milliseconds are not. Do not claim the MNIST reversal generalises to every high-dimensional set without testing it.")

# 14 --------------------------------------------------------------- takeaways
s = new()
title(s, "Three things to take away")
rule(s)
tx(s, 0.9, 2.3, 11.4, 3.2,
   "1   Distance-aware seeding is not uniformly better; it is dimension-dependent.\n\n2   Report the failure rate, not only the median: the median hides the reversal.\n\n3   On high-dimensional data, restarts beat a cleverer seed.",
   size=20, color=INK, spacing=1.5)
tx(s, 0.9, 6.0, 11.4, 1.1,
   "Repository: one command rebuilds every table and figure.  Presenter split (needs confirmation):\nNabil slides 1-5 · Omar slides 6-9 · Somaya slides 10-14.",
   size=13, color=GRAY, spacing=1.3)
notes(s, "9:20-10:00  Close on the three sentences. Then hand over: the split above is a proposal and needs their confirmation before the session.")

prs.save(OUT)
print("saved", OUT, len(prs.slides.__iter__.__self__._sldIdLst), "slides")
