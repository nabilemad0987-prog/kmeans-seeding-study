---
title: "When Distance-Aware Seeding Pays Off, and When It Reverses"
subtitle: "A 2,800-run comparison of four K-means initialisation strategies on synthetic and real instances"
---

Nabil Emad Salah El-Sayed Negm, Omar Mohamed El-Sayed Mostafa El-Kenany, Somaya Hisham El-Sayed Ahmed Ali Gomaa

Kafrelsheikh University, Faculty of Artificial Intelligence, Kafrelsheikh, Egypt

Algorithms Course Project, supervised by Dr. Fatma Talaat

# Abstract

K-means is sensitive to its initial centres, and distance-aware seeding is widely assumed to pay for itself. We ask, in one sentence: **on which instances does a distance-aware seeding rule lower the final objective, and on which does it lose to uniform random seeding?** Four rules are compared inside one C++17 implementation that shares the Lloyd loop, the data layout, the compiler and the flags: first-k, uniform random, K-means++ and canonical K-means|| with its weighted reduction. Each rule runs on eleven instances with 40 seeds and matched random streams, 1,760 timed runs, plus a 240-run scaling study and an 800-run ablation. The answer depends on dimension. On MNIST (10,000 points, 784 dimensions, k = 10) uniform random seeding reached a median inertia 1.13% below K-means++ (5,666,791 against 5,731,762; Holm-corrected p = 7.5e-8) and missed the best basin in 2.5% of runs against 70%. On the four-centre synthetic sets of the original study, K-means++ cut the failure rate from 60% to 15% at n = 1,000 and from 52.5% to 30% at n = 10,000. On the two mid-dimensional real sets the seeded rules were statistically indistinguishable. Median-only reporting at ten repetitions cannot see any of this; the failure rate can.

# 1 Introduction

Lloyd's algorithm converges to a local optimum, and the seeding rule decides which one. The two rules with theory behind them, K-means++ [arthur2007] and K-means|| [bahmani2012], sample centres with probability proportional to the squared distance to the nearest centre already chosen, so that the first centres land far apart. The argument for them is a constant-factor approximation guarantee in expectation. The argument against them is that a guarantee about the expectation of the potential is not a guarantee about the objective a single run returns, and that on high-dimensional data "far apart" can mean "an outlier".

This paper measures which effect dominates, under conditions where the measurement can fail. Our research question is the sentence in the abstract: on which instances does a distance-aware rule win, and on which does it lose to uniform random seeding?

Contributions:

- A single implementation in which four seeding rules share one Lloyd loop, one data layout, one compiler and one flag set, with matched random streams, so that a difference in the result is a difference in the seeding rule and nothing else.
- A measurement design built on failure rates and upper quartiles rather than medians alone, with 40 seeds per cell and Wilcoxon signed-rank tests Holm-corrected over all 66 pairwise comparisons.
- A reproduction of the original study's synthetic table to three significant figures, and the identification of the generator parameter that the original text left ambiguous.
- A reversal: on MNIST, uniform random seeding is significantly better than K-means++, in the median and in the tail.
- A log-log scaling study against the O(n k d I) bound, an ablation over the K-means++ greedy trials and the K-means|| oversampling factor and round count, and an instance-level account of where each rule fails.

# 2 Related work

Work on k-means seeding falls into three groups. The first establishes the objective and the local-search view: Lloyd's original note [lloyd1982], MacQueen's formulation [macqueen1967], the local-search approximation of Kanungo et al. [kanungo2002], and the smoothed analysis of Lloyd-type methods by Ostrovsky et al. [ostrovsky2013]. The second proposes seeding rules: K-means++ [arthur2007], its scalable successor K-means|| [bahmani2012], the web-scale variant of Sculley [sculley2010], and the fast provably-good seedings of Bachem et al. [bachem2016]. The third measures them empirically: Celebi, Kingravi and Vela [celebi2013] compare nine initialisation methods and find K-means++ a good default but not uniformly best; Fränti and Sieranoja [franti2019] show that better initialisation and repeats interact strongly and that restarts can dominate the choice of rule.

Our study sits in the third group and differs from it in two ways. First, the comparison is run at a seed count and a pairing discipline where a difference in the tail is detectable: the earlier studies that report "no significant difference" typically have ten repetitions and unpaired runs, which our own power analysis shows cannot separate rules whose medians differ by one percent. Second, we report the failure rate as a first-class statistic. That is the statistic on which the rules differ most, and the one that a median hides.

# 3 Problem, algorithms and complexity

Given n points in R^d and an integer k, k-means minimises the within-cluster sum of squares (inertia). Lloyd's algorithm alternates assignment and update; one iteration costs O(n k d), and with I iterations a run costs O(n k d I) plus the seeding cost.

- **First-k.** The first k points in file order. O(k d), no randomness, deterministic.
- **Uniform random.** k distinct points drawn uniformly without replacement. O(k d).
- **K-means++** [arthur2007]. First centre uniform, then each next centre sampled with probability proportional to D(x)^2, the squared distance to the nearest chosen centre. Seeding costs O(n k d); the greedy variant draws T candidates per step and keeps the one that minimises the resulting potential, costing O(T n k d).
- **K-means||** [bahmani2012]. First centre uniform, then O(log psi) rounds in which each point is sampled independently with probability min(1, l D(x)^2 / phi(C)), l = 2k by default, followed by the weighted reduction: every sampled point is weighted by the number of original points closer to it than to any other sampled point, and the k centres are drawn from that weighted set by weighted K-means++. The reduction is implemented in full; nothing here is a "simplified" K-means||.

# 4 Implementation

One C++17 program, one translation unit, compiled with `g++ 11.4.0` at `-O3 -std=c++17 -march=native`. The data are row-major `float32`; sums and the reported objective are `float64`. Every rule draws from one `std::mt19937_64` seeded with the run seed, so seed i starts from the same point under every rule: the streams are matched, and (rule A, seed i) and (rule B, seed i) are a paired observation. Assignment uses the norm identity with an eight-accumulator float dot product, which the compiler vectorises without `-ffast-math`; the reported inertia is then recomputed in `float64` from the final centres, so no reported number carries float rounding. Convergence stops when the centre displacement falls below 1e-4 or at 300 iterations, identically for every rule. Empty clusters keep their centre.

Correctness is established before any timing is trusted. On a 6-point 1-D instance with k = 2 the global optimum is found by exhaustive enumeration, and all 80 runs reach it. On an 8-point 2-D instance with k = 3 the enumeration gives 3.0 and the best of 80 runs reaches it; that instance has three Lloyd fixed points (3.0, 3.333, 4.0), which is a useful reminder that "the algorithm is correct" and "every run is optimal" are different claims. The reported objective is recomputed independently in numpy `float64` from the centres the binary dumps and agrees to better than 1e-6; cluster sizes sum to n; repeated runs are bit-identical; the vectorised kernel agrees with the exact `float64` kernel on every instance tested; and the distance-aware rules never emit duplicate centres.

# 5 Experimental setup

**Instances.** Eleven, all z-scored per feature: Iris [fisher1936]; three synthetic sets of 1,000, 5,000 and 10,000 points with four generating centres, four features, `cluster_std = 1.2` and generator seeds 11, 12, 13, which is the recipe of the original study and is reproduced here at k = 4; the same three sets generated with three centres at k = 3, kept as a control; UCI Wine (178 x 13, k = 3); UCI Optical Digits, training split (3,823 x 64, k = 10); UCI Image Segmentation, train and test (2,310 x 19, k = 7); and MNIST [lecun1998] as 10,000 training images, 1,000 per digit (784 dimensions, k = 10). Sources, SHA-256 of each raw download and the exact preprocessing are recorded in the repository manifest.

**Design.** Every rule runs on every instance with seeds 0 to 39, after a warm-up run per cell that is discarded, in a fresh process per run. Time covers seeding and Lloyd only; data loading is excluded. Peak RSS is the process high-water mark.

**Statistics.** For each instance and rule we report the median, Q1, Q3, IQR, the fraction of runs within 1% of the best objective found on that instance, and the failure rate, which is the complement of that fraction. Pairwise comparisons use the Wilcoxon signed-rank test [wilcoxon1945] on the 40 matched pairs, Holm-corrected [holm1979] within each instance's family of six comparisons and again across all 66 comparisons at once; we report the stricter of the two.

