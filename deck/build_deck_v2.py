# -*- coding: utf-8 -*-
"""Designed rebuild of the 10-minute deck.

Design system
  display face : Cambria (serif)      body face : Calibri
  palette      : deep navy, warm paper, one ochre accent, one oxblood signal
  every slide  : top accent bar, kicker, one large statement, footer progress + counter
  no shadows, no gradients, no stock imagery, no clip art, no emoji.

Content, order and every number are identical to the paper's tables.
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "deck", "hires")
OUT = os.path.join(ROOT, "deck", "KMeans_Seeding_Deck.pptx")

# ------------------------------------------------------------------ palette
DARK = RGBColor(0x0D, 0x11, 0x17)
DARK_PANEL = RGBColor(0x16, 0x1C, 0x24)
PAPER = RGBColor(0xFB, 0xF8, 0xF2)
INK = RGBColor(0x0D, 0x11, 0x17)
SLATE = RGBColor(0x55, 0x5D, 0x66)
HAIR = RGBColor(0xDE, 0xD7, 0xC9)
HAIR_DARK = RGBColor(0x2B, 0x31, 0x39)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MIST = RGBColor(0xBE, 0xC4, 0xCB)      # secondary text on dark
ACCENT = RGBColor(0xE0, 0x40, 0x2A)    # ochre, on paper
ACCENT_BRIGHT = RGBColor(0xFF, 0x5A, 0x3C)
GHOST = RGBColor(0xEC, 0xE5, 0xD8)
GHOST_DARK = RGBColor(0x1B, 0x21, 0x29)  # same accent, on dark
ALERT = RGBColor(0x2C, 0x4A, 0x6E)     # oxblood, the losing side only
ALERT_BRIGHT = RGBColor(0x7F, 0xA6, 0xCC)

DBL = "\u2016"   # double vertical bar: one glyph, so the token never opens a gap

DISPLAY = "Cambria"
BODY = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
W, H = 13.333, 7.5
M = 0.85
CW = W - 2 * M
BLANK = prs.slide_layouts[6]
TOTAL = 14


# ------------------------------------------------------------------ helpers
def rect(s, x, y, w, h, color):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def text(s, x, y, w, h, body, size=16, font=BODY, bold=False, color=INK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, ls=1.0, sa=0, spc=0,
         italic=False, caps=False):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    body = body.replace("||", DBL)
    for i, line in enumerate(body.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = ls
        p.space_before = Pt(0)
        p.space_after = Pt(sa)
        r = p.add_run()
        r.text = line.upper() if caps else line
        f = r.font
        f.name = font
        f.size = Pt(size)
        f.bold = bold
        f.italic = italic
        f.color.rgb = color
        if spc:
            r._r.get_or_add_rPr().set("spc", str(int(spc)))
    return box


def slide(dark=False, idx=None):
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, W, H, DARK if dark else PAPER)
    if idx:
        text(s, W - 3.35, H - 3.15, 3.1, 2.9, "%02d" % idx, size=185, font=DISPLAY, bold=True,
             color=GHOST_DARK if dark else GHOST, align=PP_ALIGN.RIGHT)
    rect(s, 0, 0, 0.30, H, ACCENT_BRIGHT if dark else ACCENT)
    return s


def chrome(s, idx, section, dark=False):
    """Solid top band with the section name, footer hairline, progress bar, counter."""
    rect(s, 0.30, 0, W - 0.30, 0.46, ACCENT_BRIGHT if dark else INK)
    text(s, M, 0.135, 7.6, 0.3, section, size=10.5, bold=True, spc=260, caps=True,
         color=INK if dark else WHITE)
    text(s, W - M - 1.7, 0.135, 1.7, 0.3, "%02d / %d" % (idx, TOTAL), size=10.5, bold=True,
         color=INK if dark else WHITE, align=PP_ALIGN.RIGHT)
    y = 6.90
    rect(s, M, y, CW, 0.012, HAIR_DARK if dark else HAIR)
    rect(s, M, y - 0.009, CW * idx / TOTAL, 0.03, ACCENT_BRIGHT if dark else ACCENT)
    text(s, M, 7.03, 7.6, 0.3, "Distance-aware seeding  ·  4,800 runs  ·  11 instances",
         size=9.5, color=SLATE if not dark else RGBColor(0x77, 0x88, 0x96))


def head(s, kicker, statement, dark=False, size=44, y=0.80, h=1.45, w=11.0):
    text(s, M, y, w, h, statement, size=size, font=DISPLAY, bold=True,
         color=WHITE if dark else INK, ls=1.02)


def pic(s, name, x, y, w):
    return s.shapes.add_picture(os.path.join(FIG, name), Inches(x), Inches(y), width=Inches(w))


def pic_fit(s, name, cx, y, max_w, max_h):
    """Place a figure inside a box, centred on cx, never taller than max_h."""
    path = os.path.join(FIG, name)
    from PIL import Image
    iw, ih = Image.open(path).size
    ar = iw / ih
    w = min(max_w, max_h * ar)
    h = w / ar
    return s.shapes.add_picture(path, Inches(cx - w / 2), Inches(y), width=Inches(w))


def notes(s, body):
    s.notes_slide.notes_text_frame.text = body.replace("||", DBL)


# ================================================================== 1  title (dark)
s = slide(dark=True)
text(s, M, 1.55, 7.4, 0.3, "2,800 runs  ·  11 instances  ·  4 seeding rules",
     size=11.5, bold=True, spc=220, caps=True, color=ACCENT_BRIGHT)
text(s, M, 2.05, 7.2, 2.7, "When distance-aware seeding pays off, and when it reverses",
     size=44, font=DISPLAY, bold=True, color=WHITE, ls=1.02)
rect(s, M, 4.95, 1.5, 0.035, ACCENT_BRIGHT)
text(s, M, 5.20, 7.4, 0.4, "Nabil Emad   ·   Omar El-Kenany   ·   Somaya Hisham",
     size=16, color=WHITE)
text(s, M, 5.62, 7.4, 0.6, "Kafrelsheikh University, Faculty of Artificial Intelligence",
     size=12.5, color=MIST)

text(s, 8.55, 2.35, 4.0, 1.6, "1.13%", size=96, font=DISPLAY, bold=True, color=ACCENT_BRIGHT)
rect(s, 8.62, 4.20, 1.9, 0.035, HAIR_DARK)
text(s, 8.62, 4.42, 3.9, 1.5,
     "median inertia gap on MNIST\nuniform random against K-means++\n40 matched seeds, Holm p = 7.5e-8",
     size=13, color=MIST, ls=1.45)
notes(s, "0:00-0:25  Open cold, no throat-clearing. One sentence: we asked whether the clever seeding rules "
         "actually pay for themselves, and the answer turned out to depend on dimension. The number on the "
         "right is the whole talk: at 784 dimensions the clever rule loses by about one percent of the objective.")

# ================================================================== 2  question
s = slide(idx=2)
chrome(s, 2, "The question")
head(s, "The question", "")
rect(s, M, 2.48, 0.055, 2.35, ACCENT)
text(s, M + 0.42, 2.46, 10.1, 2.5,
     "On which instances does a distance-aware seeding rule lower the final objective, "
     "and on which does it lose to uniform random seeding?",
     size=34, font=DISPLAY, bold=True, color=INK, ls=1.15)
text(s, M + 0.42, 5.22, 9.6, 1.4,
     "The guarantee these rules carry is about the expected potential, not about the objective one run "
     "returns. At 784 dimensions, \u201cfar apart\u201d can mean \u201can outlier\u201d.",
     size=17, color=SLATE, ls=1.35)
notes(s, "0:25-0:55  State the question exactly as written, then the tension. A guarantee in expectation is not "
         "a guarantee for the single run you actually get, and in high dimensions a D-squared sample can land "
         "on an outlier rather than on a cluster.")

# ================================================================== 3  answer (dark)
s = slide(dark=True, idx=3)
chrome(s, 3, "The answer", dark=True)
head(s, "The answer", "The answer depends on dimension", dark=True, size=38)
rect(s, 6.62, 2.70, 0.012, 2.30, HAIR_DARK)
text(s, M, 2.70, 5.2, 0.3, "Low and mid dimension", size=11, bold=True, spc=200, caps=True, color=ACCENT_BRIGHT)
text(s, M, 3.10, 5.2, 0.9, "60% \u2192 15%", size=54, font=DISPLAY, bold=True, color=WHITE)
text(s, M, 4.10, 5.2, 0.9, "failure rate on our own synthetic sets at n = 1,000\nmedian 644.5 \u2192 172.0",
     size=14, color=MIST, ls=1.4)
text(s, 6.95, 2.70, 5.4, 0.3, "784 dimensions", size=11, bold=True, spc=200, caps=True, color=ALERT_BRIGHT)
text(s, 6.95, 3.10, 5.4, 0.9, "2.5% vs 70%", size=54, font=DISPLAY, bold=True, color=WHITE)
text(s, 6.95, 4.10, 5.4, 0.9, "failure rate on MNIST, uniform random against K-means++\nmedian 1.13% lower",
     size=14, color=MIST, ls=1.4)
text(s, M, 6.15, 11.0, 0.4, "Both results survive Holm correction across all 66 pairwise tests.",
     size=14, italic=True, color=MIST)
notes(s, "0:55-1:40  The whole talk in one slide. On the left, at four dimensions, the clever rule cuts the "
         "failure rate by a factor of four. On the right, at 784 dimensions, it fails twenty-eight times as "
         "often as uniform random. If the audience remembers one slide, this is it.")

# ================================================================== 4  method
s = slide(idx=4)
chrome(s, 4, "Method")
head(s, "How it was measured", "One implementation, one measurement design", size=34)
rect(s, M, 2.42, CW, 0.012, HAIR)
cols = [
    ("01", "Four seeding rules", "first-k, uniform random,\nK-means++ and canonical\nK-means||, weighted reduction"),
    ("02", "Eleven instances", "Iris, six synthetic sets, Wine,\noptdigits, segmentation,\nMNIST at 784 dimensions"),
    ("03", "Forty matched seeds", "same seed, same stream,\nsame starting point for every\nrule: the pairs are comparable"),
    ("04", "Failure rate", "share of runs more than 1% above the best objective found, not just the median"),
]
for i, (num, hd, bd) in enumerate(cols):
    x = M + i * 2.95
    text(s, x, 2.62, 2.6, 0.3, num, size=12, bold=True, color=ACCENT, spc=120)
    text(s, x, 2.95, 2.65, 0.6, hd, size=17, font=DISPLAY, bold=True, color=INK, ls=1.05)
    text(s, x, 3.55, 2.65, 1.6, bd, size=13.5, color=SLATE, ls=1.35)
rect(s, M, 5.35, CW, 0.012, HAIR)
text(s, M, 5.55, 11.2, 0.4,
     "One C++17 program, one Lloyd loop, one compiler, one flag set: 1,760 timed runs, plus 240 for scaling and 800 for the ablation.",
     size=15, color=INK)
text(s, M, 6.00, 11.2, 0.4,
     "Wilcoxon signed-rank on the 40 matched pairs, Holm-corrected within each instance and again across all 66 comparisons.",
     size=13.5, color=SLATE)
notes(s, "1:40-2:30  Two things matter here. Matched streams: seed i is the same starting draw for every rule, so "
         "the pairs are comparable. And the failure rate, because that is the statistic the median hides.")

# ================================================================== 5  the reversal
s = slide(idx=5)
chrome(s, 5, "Results")
head(s, "The reversal", "On MNIST, uniform random seeding wins")
blocks = [("5,666,791", "uniform random", ACCENT), ("5,731,762", "K-means++", INK), ("5,691,673", "K-means||", INK)]
for i, (val, lab, col) in enumerate(blocks):
    x = M + i * 2.72
    text(s, x, 2.62, 2.6, 0.8, val, size=32, font=DISPLAY, bold=True, color=col)
    text(s, x, 3.42, 2.6, 0.3, lab, size=13, color=SLATE)
text(s, M, 4.02, 8.0, 0.3, "median inertia over 40 matched seeds", size=12, italic=True, color=SLATE)
rect(s, 8.95, 2.55, 0.012, 1.75, HAIR)
text(s, 9.25, 2.55, 3.3, 0.6, "1.13% lower", size=26, font=DISPLAY, bold=True, color=ACCENT)
text(s, 9.25, 3.20, 3.3, 0.9, "than K-means++\np = 7.5e-8 after Holm\nfailure rate 2.5% against 70%",
     size=12.5, color=SLATE, ls=1.4)
text(s, M, 5.05, 11.0, 1.3,
     "A D\u00b2 sample lands on a sparse, faint or slanted image. A centre on an outlier attracts a small cluster "
     "and leaves the mass of the data to the remaining k\u22121 centres. Uniform random draws from the same "
     "distribution as the data and cannot make that mistake.",
     size=15, color=SLATE, ls=1.4)
notes(s, "2:30-3:25  The headline. Say the three medians, then the failure rates, then the mechanism. The "
         "mechanism is the interesting part: it is not noise, it is what D-squared sampling does when the tail "
         "is far away.")

# ================================================================== 6  figure 2
s = slide(idx=6)
chrome(s, 6, "Results")
head(s, "Failure rate", "The failure rate separates the rules.\nThe median does not.", size=34)
pic_fit(s, "deck_fig2.png", W / 2, 2.35, 11.4, 4.30)
notes(s, "3:25-4:10  Point at the four bars that matter. Random seeding on the four-centre sets: 45 to 60 percent. "
         "K-means++ on MNIST: 70 percent. Random on MNIST: 2.5 percent. Left of centre the clever rules are "
         "shorter, on the right they are taller.")

# ================================================================== 7  synthetic win
s = slide(idx=7)
chrome(s, 7, "Results")
head(s, "Our own instances", "Where the distance-aware rules win", size=38)
text(s, M, 2.30, 11.0, 0.3, "four generating centres, k = 4   ·   median inertia, 40 seeds   ·   failure rate in brackets",
     size=12, italic=True, color=SLATE)
rows = [("n = 1,000", "644.5   (60%)", "172.0   (15%)", "172.0   (12.5%)"),
        ("n = 5,000", "750.8   (45%)", "750.8   (12.5%)", "750.8   (2.5%)"),
        ("n = 10,000", "4,426.7   (52.5%)", "1,850.3   (30%)", "1,850.3   (17.5%)")]
xs = [M, 4.55, 7.35, 10.05]
hdr = ["", "random", "K-means++", "K-means||"]
rect(s, M, 2.75, CW, 0.012, HAIR)
for j, h_ in enumerate(hdr):
    text(s, xs[j], 2.88, 2.7, 0.3, h_, size=12.5, bold=True, color=ACCENT, caps=True, spc=80)
for i, r in enumerate(rows):
    y = 3.18 + i * 0.96
    text(s, xs[0], y, 3.4, 0.6, r[0], size=15, color=SLATE)
    for j in range(1, 4):
        text(s, xs[j], y - 0.06, 2.7, 0.7, r[j], size=23, font=DISPLAY, bold=True,
             color=INK if j < 3 else ACCENT)
    rect(s, M, y + 0.74, CW, 0.008, HAIR)
text(s, M, 5.95, 11.2, 0.9,
     "At n = 1,000 both distance-aware rules beat random (by 122.7, p = 0.010, and 472.5, p = 0.0036). At n = 5,000 and 10,000 "
     "only K-means|| stays ahead (p = 0.011 and 0.046) and K-means++ ties random in the median.",
     size=12.5, color=SLATE, ls=1.35)
notes(s, "4:10-5:00  The original story survives, with one correction: at the two larger sizes K-means++ ties random "
         "in the median and only K-means|| stays ahead. The failure rates are where the separation is clearest: "
         "60 percent down to 15 at the smallest size.")

# ================================================================== 8  reproduction
s = slide(idx=8)
chrome(s, 8, "Reproduction")
head(s, "Why the earlier run disagreed", "Centres and k, not the seeding rule", size=38)
text(s, M, 2.35, 5.3, 0.3, "four centres, k = 4", size=11, bold=True, spc=200, caps=True, color=ACCENT)
text(s, M, 2.75, 5.3, 2.4, "171.995 \u2192 172.0\n750.844 \u2192 750.8\n1,850.339 \u2192 1,850.3\n4,427.111 \u2192 4,426.7",
     size=22, font=DISPLAY, color=INK, ls=1.45)
text(s, M, 5.35, 5.3, 0.4, "reproduces the earlier table to three significant figures", size=12.5, color=SLATE)
rect(s, 6.55, 2.35, 0.012, 3.1, HAIR)
text(s, 6.95, 2.35, 5.3, 0.3, "three centres, k = 3", size=11, bold=True, spc=200, caps=True, color=ALERT)
text(s, 6.95, 2.75, 5.3, 2.4, "159.4\n713.2\n3,192.0", size=22, font=DISPLAY, color=ALERT, ls=1.45)
text(s, 6.95, 5.05, 5.3, 0.4, "none of which matches", size=12.5, color=SLATE)
text(s, M, 5.80, 11.2, 0.8,
     "The generator call in the earlier text did not pin the number of centres. With four, the synthetic table reproduces; "
     "the three-centre sets are kept in the repository as a labelled control.",
     size=12.5, color=SLATE, ls=1.35)
notes(s, "5:00-5:40  Be honest here: the first rerun used three centres and did not reproduce the earlier table, which "
         "is how the mismatch was found. With four centres it reproduces to three significant figures.")

# ================================================================== 9  no separation
s = slide(idx=9)
chrome(s, 9, "Results")
head(s, "The null result", "Where the rules do not separate", size=38)
text(s, M, 2.30, 11.0, 0.3, "median inertia, 40 seeds", size=12, italic=True, color=SLATE)
rows = [("optdigits   3,823 \u00d7 64,  k = 10", "154,823", "154,503", "154,558", "155,582"),
        ("segmentation   2,310 \u00d7 19,  k = 7", "14,107.0", "13,661.1", "13,716.4", "14,774.8")]
xs = [M, 4.95, 6.85, 8.75, 10.65]
hdr = ["", "random", "K-means++", "K-means||", "first-k"]
rect(s, M, 2.72, CW, 0.012, HAIR)
for j, h_ in enumerate(hdr):
    text(s, xs[j], 2.85, 1.9, 0.3, h_, size=12.5, bold=True, color=ACCENT, caps=True, spc=80)
for i, r in enumerate(rows):
    y = 3.30 + i * 1.00
    text(s, xs[0], y + 0.08, 3.9, 0.4, r[0], size=13.5, color=SLATE)
    for j in range(1, 5):
        text(s, xs[j], y, 1.9, 0.6, r[j], size=20, font=DISPLAY, bold=(j == 4),
             color=INK if j < 4 else ACCENT)
    rect(s, M, y + 0.78, CW, 0.008, HAIR)
text(s, M, 5.55, 11.2, 1.3,
     "Every Holm-adjusted p-value among the three seeded rules is 1 on both sets: no separation at all. first-k is "
     "significantly worse than K-means++ (p = 0.0049 and 4.2e-4) but not worse than random, which is why first-k is "
     "not the straw man it looks like.",
     size=13, color=SLATE, ls=1.4)
notes(s, "5:40-6:20  The null result that is still a result: in the sixties and teens of dimensions the choice of rule "
         "does not matter in the median. But first-k being worse than the seeded rules, and not worse than random, "
         "is itself informative.")

# ================================================================== 10 scaling
s = slide(idx=10)
chrome(s, 10, "Scaling")
head(s, "Scaling", "One Lloyd run follows the O(n k d I) bound", size=38)
pic_fit(s, "deck_fig3.png", M + 3.85, 2.40, 7.70, 4.20)
text(s, 8.85, 2.45, 3.7, 0.3, "fitted log-log slope", size=11, bold=True, spc=200, caps=True, color=ACCENT)
slopes = [("1.016 \u00b1 0.056", "K-means++"), ("1.061 \u00b1 0.111", "random"),
          ("1.071 \u00b1 0.009", "K-means||"), ("1.508", "first-k")]
for i, (v, lab) in enumerate(slopes):
    y = 2.85 + i * 0.72
    text(s, 8.85, y, 2.0, 0.4, v, size=17, font=DISPLAY, bold=True,
         color=ACCENT if i == 3 else INK)
    text(s, 8.85, y + 0.34, 2.6, 0.3, lab, size=12, color=SLATE)
text(s, 8.85, 5.95, 3.7, 0.8, "Theory is 1. first-k leaves the line because its iteration count grows with n.",
     size=12, italic=True, color=SLATE, ls=1.3)
notes(s, "6:20-7:00  The three seeded rules track the bound. first-k departs at 1.5, and the reason is iterations, not "
         "inner-loop cost: bad centres mean more passes before convergence.")

# ================================================================== 11 ablation
s = slide(idx=11)
chrome(s, 11, "Ablation")
head(s, "Ablation", "The cheap setting is the right setting", size=38)
pic_fit(s, "deck_fig4.png", M + 4.65, 2.40, 9.30, 3.65)
text(s, 10.30, 2.55, 2.3, 0.3, "at most", size=11, bold=True, spc=200, caps=True, color=ACCENT)
text(s, 10.30, 2.90, 2.4, 0.6, "1.5%", size=34, font=DISPLAY, bold=True, color=ACCENT)
text(s, 10.30, 3.55, 2.4, 0.5, "movement in the median", size=12, color=SLATE, ls=1.3)
rect(s, 10.30, 4.25, 2.2, 0.012, HAIR)
text(s, 10.30, 4.45, 2.4, 1.6, "greedy trials 1 \u2192 8\n+1.4\u00d7 cost\n\nl = 4k, 6 rounds\n+8\u00d7 cost",
     size=12.5, color=SLATE, ls=1.35)
text(s, M, 6.22, 11.3, 0.5,
     "Chosen on four instances and tested on the other seven, 8 greedy trials cut MNIST failures from 70% to 2.5% at "
     "1.4\u00d7 the seeding cost; scikit-learn's KMeans agrees with our medians on 19 of 22 pairs and is slower everywhere.",
     size=12, italic=True, color=SLATE, ls=1.3)
notes(s, "7:00-7:45  Neither knob buys anything on its own: 1.5 percent at most, and only on optdigits, for up to 8 times "
         "the cost. But the trial count is not worthless: chosen on four instances and tested on the other seven, eight "
         "trials takes MNIST failures from 70 percent to 2.5. And scikit-learn, run on the same seeds, agrees with our "
         "medians on 19 of 22 pairs, so this is not an artefact of our implementation.")

# ================================================================== 12 failures
s = slide(idx=12)
chrome(s, 12, "Failure cases")
head(s, "Case studies", "Three failures, read off the records", size=38)
items = [("blobs4_1000, seed 1, random", "1,951.7", "11.3\u00d7 worse than the best run. Three centres inside one true cluster: sizes 750, 112, 70, 68."),
         ("blobs4_10000, seed 11, random", "10,181.6", "5.5\u00d7 worse. One centre holds 5,000 points drawn from two true clusters."),
         ("MNIST, seed 24, K-means++", "5,902,190", "4.4% worse. Four centres spent on seven images: sizes 4, 1, 1, 1.")]
for i, (lab, big, why) in enumerate(items):
    y = 2.35 + i * 1.45
    text(s, M, y, 3.6, 0.6, lab, size=13, color=SLATE, ls=1.3)
    text(s, 4.65, y - 0.10, 3.0, 0.6, big, size=25, font=DISPLAY, bold=True, color=ACCENT)
    text(s, 7.85, y - 0.02, 4.6, 0.9, why, size=12.5, color=INK, ls=1.3)
    rect(s, M, y + 1.05, CW, 0.008, HAIR)
text(s, M, 6.55, 11.0, 0.4, "In each case the mechanism is visible in the cluster sizes, not only in the objective.",
     size=12.5, italic=True, color=SLATE)
notes(s, "7:35-8:25  Three runs, read off the records. The first two are random seeding collapsing clusters into one "
         "centre. The third is the MNIST mechanism caught in the act: four centres spent on seven images.")

# ================================================================== 13 boundary
s = slide(idx=13)
chrome(s, 13, "Limitations")
head(s, "The boundary of the claim", "What this supports, and what it does not", size=38)
text(s, M, 2.45, 5.3, 0.3, "what this supports", size=11, bold=True, spc=200, caps=True, color=ACCENT)
sup = ["Four rules, eleven instances, one machine", "The failure rate as the deciding statistic",
       "The median alone hides the reversal"]
for i, t in enumerate(sup):
    y = 2.90 + i * 0.95
    text(s, M, y, 5.1, 0.8, t, size=16, color=INK, ls=1.3)
    rect(s, M, y + 0.68, 5.1, 0.008, HAIR)
rect(s, 6.75, 2.45, 0.012, 3.3, HAIR)
text(s, 7.15, 2.45, 5.2, 0.3, "what it does not", size=11, bold=True, spc=200, caps=True, color=ALERT)
lim = ["Timings from one shared vCPU are indicative only", "Peak RSS includes a 12 MB process floor",
       "The blobs are easy: they separate only in the tail", "No parallel implementation was attempted"]
for i, t in enumerate(lim):
    y = 2.90 + i * 0.80
    text(s, 7.15, y, 5.1, 0.7, t, size=14.5, color=SLATE, ls=1.3)
    rect(s, 7.15, y + 0.62, 5.1, 0.008, HAIR)
notes(s, "8:25-9:15  Say plainly what the evidence covers. The objectives, failure rates and p-values are "
         "machine-independent; the milliseconds are not. Do not claim the MNIST reversal generalises to every "
         "high-dimensional set without testing it.")

# ================================================================== 14 takeaways (dark)
s = slide(dark=True, idx=14)
chrome(s, 14, "Takeaways", dark=True)
head(s, "Takeaways", "Three things to take away", dark=True, size=40)
tk = [("1", "Distance-aware seeding is not uniformly better: it depends on dimension."),
      ("2", "Report the failure rate, not only the median. The median hides the reversal."),
      ("3", "On high-dimensional data, restarts beat a cleverer seed.")]
for i, (num, t) in enumerate(tk):
    y = 2.30 + i * 1.18
    text(s, M, y, 0.7, 0.5, num, size=20, font=DISPLAY, bold=True, color=ACCENT_BRIGHT)
    text(s, M + 0.75, y - 0.04, 10.3, 0.9, t, size=24, font=DISPLAY, bold=True, color=WHITE, ls=1.15)
    rect(s, M, y + 0.92, CW, 0.008, HAIR_DARK)
text(s, M, 6.00, 4.0, 0.3, "presenter split", size=10.5, bold=True, spc=200, caps=True, color=ACCENT_BRIGHT)
text(s, M, 6.30, 11.2, 0.4,
     "Nabil Emad  slides 1\u20135      ·      Omar El-Kenany  slides 6\u20139      ·      Somaya Hisham  slides 10\u201314",
     size=13, color=MIST)
notes(s, "9:15-10:00  Close on the three sentences, then hand over. The split above is a proposal and needs the "
         "three of them to confirm it before the session.")

prs.save(OUT)
print("saved", OUT, len(prs.slides._sldIdLst), "slides")
