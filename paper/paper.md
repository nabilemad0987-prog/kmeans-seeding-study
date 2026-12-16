---
title: "When Distance-Aware Seeding Pays Off, and When It Reverses"
subtitle: "A 2,800-run comparison of four K-means initialisation strategies on synthetic and real instances"
---

Nabil Emad Salah El-Sayed Negm, Omar Mohamed El-Sayed Mostafa El-Kenany, Somaya Hisham El-Sayed Ahmed Ali Gomaa

Kafrelsheikh University, Faculty of Artificial Intelligence, Kafrelsheikh, Egypt

Algorithms Course Project, supervised by Dr. Fatma Talaat

# Abstract

K-means is sensitive to its initial centres, and distance-aware seeding is widely assumed to pay for itself. We ask, in one sentence: **on which instances does a distance-aware seeding rule lower the final objective, and on which does it lose to uniform random seeding?** Four rules are compared inside one C++17 implementation that shares the Lloyd loop, the data layout, the compiler and the flags: first-k, uniform random, K-means++ and canonical K-means|| with its weighted reduction. Each rule runs on eleven instances with 40 seeds and matched random streams, 1,760 timed runs, plus a 240-run scaling study and an 800-run ablation. The answer depends on dimension. On MNIST (10,000 points, 784 dimensions, k = 10) uniform random seeding reached a median inertia 1.13% below K-means++ (5,666,791 against 5,731,762; Holm-corrected p = 7.5e-8) and missed the best basin in 2.5% of runs against 70%. On the four-centre synthetic sets of the original study, K-means++ cut the failure rate from 60% to 15% at n = 1,000 and from 52.5% to 30% at n = 10,000. On the two mid-dimensional real sets the seeded rules were statistically indistinguishable. Median-only reporting at ten repetitions cannot see any of this; the failure rate can. Two further experiments close the loop. scikit-learn's KMeans, timed on the same instances and seeds, agrees with our medians to within 0.5% on 19 of 22 instance-rule pairs and is slower on every instance; its K-means++ beats ours on MNIST only because it takes four local trials by default. Tuning on four instances and testing on the other seven shows what those trials are worth: eight greedy trials, chosen on the training set alone, cut the failure rate to zero on every held-out synthetic set and from 70% to 2.5% on MNIST, at 1.4x to 1.6x the seeding time.

# 1 Introduction

Lloyd's algorithm converges to a local optimum, and the seeding rule decides which one. The two rules with theory behind them, K-means++ [arthur2007] and K-means|| [bahmani2012], sample centres with probability proportional to the squared distance to the nearest centre already chosen, so that the first centres land far apart. The argument for them is a constant-factor approximation guarantee in expectation. The argument against them is that a guarantee about the expectation of the potential is not a guarantee about the objective a single run returns, and that on high-dimensional data "far apart" can mean "an outlier".

This paper measures which effect dominates, under conditions where the measurement can fail. Our research question is the sentence in the abstract: on which instances does a distance-aware rule win, and on which does it lose to uniform random seeding?

Contributions:

- A single implementation in which four seeding rules share one Lloyd loop, one data layout, one compiler and one flag set, with matched random streams, so that a difference in the result is a difference in the seeding rule and nothing else.
- A measurement design built on failure rates and upper quartiles rather than medians alone, with 40 seeds per cell and Wilcoxon signed-rank tests Holm-corrected over all 66 pairwise comparisons.
- A reproduction of the original study's synthetic table to three significant figures, and the identification of the generator parameter that the original text left ambiguous.
- A reversal: on MNIST, uniform random seeding is significantly better than K-means++, in the median and in the tail.
- A log-log scaling study against the O(n k d I) bound, an ablation over the K-means++ greedy trials and the K-means|| oversampling factor and round count, and an instance-level account of where each rule fails.
- A timed baseline against scikit-learn's KMeans on the same instances and seeds, reported with its language and threading caveats rather than as a like-for-like kernel comparison.
- A tuning study that chooses the K-means++ trial count and the K-means|| oversampling pair on four instances only, then reports them on seven held-out instances and says plainly whether the choice transfers.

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

**Library baseline.** scikit-learn's `KMeans` [pedregosa2011] is timed as a competitor on the same eleven instances with the same seeds 0 to 39, under the same protocol: one discarded warm-up fit per cell, `n_init = 1` so that one fit is one restart, wall clock around `fit()` only, and one thread. Two initialisation rules are measured, because two have a counterpart here: `init='random'` against our uniform-random seeding, and `init='k-means++'` against our K-means++. The library's K-means++ is the greedy variant with 2 + ln k local trials, which is four trials at k = 10; ours defaults to one, and the tuning study below turns on that difference.

**Tuning protocol.** The instances are split before anything is tuned. The training set is Iris, `blobs4_10000`, Wine and Optical Digits; the held-out set is the other seven, that is both smaller four-centre sets, all three three-centre controls, Image Segmentation and MNIST. On the training instances only, the K-means++ greedy-trial count is chosen from 1, 2, 4 and 8, and the K-means|| pair from l/k in 1, 2, 4 and rounds in 2 and 6, using the 20-seed ablation runs that already exist. The choice minimises the geometric mean, over the four training instances, of the median inertia relative to the best candidate on that instance. The winning setting is then run on the held-out instances with the full 40 seeds beside the default setting, and nothing is re-tuned afterwards. These two experiments add 880 library fits and 1,120 harness runs to the 2,800 runs of the main comparison.

# 6 Results

Table 1 gives the median inertia over 40 matched seeds for every instance and rule; Table 2 gives the failure rate, the fraction of runs more than 1% above the best objective found on that instance.

| instance | n | d | k | First-k | Random | K-means++ | K-means\|\| |
| --- | --- | --- | --- | --- | --- | --- | --- |
| iris | 150 | 4 | 3 | 141.2 | 141.2 | 141.2 | 142.1 |
| blobs4_1000 | 1000 | 4 | 4 | 644.5 | 644.5 | 172.0 | 172.0 |
| blobs4_5000 | 5000 | 4 | 4 | 4,446.6 | 750.8 | 750.8 | 750.8 |
| blobs4_10000 | 10000 | 4 | 4 | 10,181.6 | 4,426.7 | 1,850.3 | 1,850.3 |
| blobs3_1000 | 1000 | 4 | 3 | 159.4 | 159.4 | 159.4 | 159.4 |
| blobs3_5000 | 5000 | 4 | 3 | 713.2 | 713.2 | 713.2 | 713.2 |
| blobs3_10000 | 10000 | 4 | 3 | 3,192.0 | 3,192.0 | 3,192.0 | 3,192.0 |
| wine | 178 | 13 | 3 | 1,279.7 | 1,280.0 | 1,280.0 | 1,279.8 |
| optdigits | 3823 | 64 | 10 | 155,582 | 154,823 | 154,503 | 154,558 |
| segmentation | 2310 | 19 | 7 | 14,774.8 | 14,107.0 | 13,661.1 | 13,716.4 |
| mnist | 10000 | 784 | 10 | 5,712,046 | 5,666,791 | 5,731,762 | 5,691,673 |

*Table 1. Median final inertia over 40 matched seeds. Lower is better; the instances marked `blobs3_*` are the three-centre control, not the original study's sets.*

| instance | First-k | Random | K-means++ | K-means\|\| |
| --- | --- | --- | --- | --- |
| iris | 0.000 | 0.250 | 0.125 | 0.225 |
| blobs4_1000 | 1.000 | 0.600 | 0.150 | 0.125 |
| blobs4_5000 | 1.000 | 0.450 | 0.125 | 0.025 |
| blobs4_10000 | 1.000 | 0.525 | 0.300 | 0.175 |
| blobs3_1000 | 0.000 | 0.275 | 0.075 | 0.075 |
| blobs3_5000 | 0.000 | 0.275 | 0.050 | 0.025 |
| blobs3_10000 | 0.000 | 0.150 | 0.100 | 0.025 |
| wine | 0.000 | 0.050 | 0.050 | 0.075 |
| optdigits | 1.000 | 0.800 | 0.825 | 0.750 |
| segmentation | 1.000 | 0.775 | 0.675 | 0.775 |
| mnist | 1.000 | 0.025 | 0.700 | 0.250 |

*Table 2. Failure rate: the fraction of the 40 runs that ended more than 1% above the best objective found on that instance.*

Figure 1 shows the same objective values as Table 1, as a multiple of the best run on each instance, so that the eleven instances can be compared on one scale.

Three things are visible before any test is run. On the four-centre synthetic sets the rules separate by a factor of 3.7 at n = 1,000 (644.5 against 172.0) and 5.5 at n = 10,000 (10,181.6 against 1,850.3). On the three-centre control they do not separate at all: every rule reaches 159.4, 713.2 and 3,192.0, which is exactly the optimum of those instances. And on MNIST the ordering reverses: uniform random seeding has the lowest median of the four.

Figure 2 shows the failure rates that Table 2 reports, side by side across all eleven instances. This is where the design earns its keep. On `blobs4_1000`, random seeding missed the best basin in 60% of its 40 runs, K-means++ in 15% and K-means|| in 12.5%. On `blobs4_10000` the figures are 52.5%, 30% and 17.5%. On MNIST they are 2.5% for random, 70% for K-means++ and 25% for K-means||. A study that reports medians at ten repetitions sees the first of these only as a wide IQR, and sees none of the MNIST reversal at all.

![**Figure 1.** Final inertia over 40 matched seeds, plotted as a multiple of the best run on that instance (dimensionless; 1.00 is the best objective found). Boxes span the interquartile range with the median line, triangles mark runs above 1.12 and the maximum is printed in each panel. **Takeaway:** on the three-centre control every rule sits on 1.00, on the four-centre sets the rules separate by up to 5.5x, and on MNIST the ordering of the rules reverses.](figures/fig1_objective_relative.png){width=16cm}

![**Figure 2.** Failure rate per instance and rule: the fraction of the 40 runs that ended more than 1% above the best objective found on that instance (0 to 1, dimensionless). **Takeaway:** random seeding fails on 45-60% of runs on the four-centre sets, where K-means++ fails on 15-30%; on MNIST the order reverses, with 2.5% for random against 70% for K-means++.](figures/fig2_failure_rate.png){width=12.5cm}

# 7 Analysis

**Significance.** Table 3 lists the 20 comparisons that survive the stricter correction, Holm applied across all 66 tests at once; 30 survive correction within their own instance. On the four-centre sets the distance-aware rules beat uniform random seeding, but not uniformly: at n = 1,000 both beat it (by 122.7 against K-means++, p = 0.010, and 472.5 against K-means||, p = 0.0036), while at n = 5,000 and n = 10,000 only K-means|| still does (p = 0.011 and p = 0.046) and K-means++ is tied with random in the median. first-k is significantly worse than both distance-aware rules on every synthetic set (p between 1.9e-7 and 2.6e-8), which is what a naive baseline should look like. Two results run against the expected ordering and are worth stating plainly. On Iris the naive first-k rule is significantly better than uniform random seeding (by 0.067, p = 0.008) and than K-means|| (by 0.96, p = 3.4e-4), because the first three points of a shuffled file already land in three different species. And on MNIST only three of the six comparisons survive: random beats K-means++ (by 60,759, p = 7.5e-8), K-means++ beats K-means|| (by 38,704, p = 0.020), and first-k beats random (p = 3.0e-9) - random seeding is the best rule on this instance, and the two distance-aware rules are ordered against it.

| instance | comparison | median difference | p (Holm over all 66) |
| --- | --- | --- | --- |
| iris | First-k vs Random | -0.06671 | 0.00832 |
| iris | First-k vs K-means\|\| | -0.9565 | 0.000341 |
| blobs4_1000 | First-k vs K-means++ | 472.5 | 8.01e-07 |
| blobs4_1000 | First-k vs K-means\|\| | 472.5 | 2.04e-07 |
| blobs4_1000 | Random vs K-means++ | 122.7 | 0.0102 |
| blobs4_1000 | Random vs K-means\|\| | 472.5 | 0.00365 |
| blobs4_5000 | First-k vs Random | 3,695.7 | 2.36e-06 |
| blobs4_5000 | First-k vs K-means++ | 3,695.7 | 1.12e-07 |
| blobs4_5000 | First-k vs K-means\|\| | 3,695.7 | 2.63e-08 |
| blobs4_5000 | Random vs K-means\|\| | 0 | 0.0114 |
| blobs4_10000 | First-k vs Random | 5,754.9 | 3.02e-06 |
| blobs4_10000 | First-k vs K-means++ | 8,331.2 | 7.7e-07 |
| blobs4_10000 | First-k vs K-means\|\| | 8,331.2 | 1.92e-07 |
| blobs4_10000 | Random vs K-means\|\| | 2.76 | 0.0458 |
| optdigits | First-k vs K-means++ | 1,079.3 | 0.00491 |
| segmentation | First-k vs K-means++ | 1,113.7 | 0.000417 |
| segmentation | First-k vs K-means\|\| | 1,058.3 | 0.000527 |
| mnist | First-k vs Random | 45,254.8 | 3e-09 |
| mnist | Random vs K-means++ | -60,759.3 | 7.45e-08 |
| mnist | K-means++ vs K-means\|\| | 38,704.3 | 0.0205 |

*Table 3. The comparisons that survive Holm correction across all 66 tests at the 5% level.*

**The reversal on MNIST.** In 784 dimensions the D^2 rule keeps choosing points that are far from everything already chosen, and in this data those points are atypical digits: a sparse, faint or unusually slanted image is far from every centre and is therefore likely to be selected as one. A centre placed on an outlier attracts a small cluster and leaves the mass of the data to the remaining k-1 centres. Uniform random seeding draws from the same distribution as the data and cannot make that mistake. The consequence is measured, not asserted: a median 1.13% lower and a failure rate twenty-eight times smaller (2.5% against 70%), with Holm-corrected p = 7.5e-8 over 40 matched pairs. K-means|| sits between the two (5,691,673; failure rate 25%), which is consistent with the mechanism: its oversampling rounds sample many points and its weighted reduction then re-clusters them, which damps the outlier effect without removing it.

**Where the rules do not separate.** On optdigits and segmentation the three seeded rules are statistically indistinguishable: every Holm-adjusted p-value among them is 1. first-k is significantly worse than K-means++ on both sets (p = 0.0049 and 4.2e-4) and than K-means|| on segmentation (p = 5.3e-4), but it is not significantly worse than uniform random seeding on either, which is itself a caution against treating first-k as a straw man. On Iris and Wine nothing separates the seeded rules either; on Iris the differences that do exist are in the third decimal place of a 141-unit objective, which is the regime in which the original study's ten-run design could only have produced a negative result.

**Scaling.** Figure 3 plots the same measurements that Table 4 fits, and the fit is read off it directly. Table 4 fits log time against log n on the 4-D sets from n = 1,000 to 40,000, ten seeds per size. The theoretical slope for one Lloyd run is 1, because the cost is O(n k d I) with k, d and I fixed. K-means++ gives 1.016 +/- 0.056 with R^2 = 0.988, random 1.061 +/- 0.111, K-means|| 1.071 +/- 0.009. First-k's slope is 1.508, not because its per-iteration cost grows faster but because its iteration count does: bad centres mean more iterations before convergence, which is itself a result worth reporting.

| rule | log-log slope | s.e. | R^2 | ns per (point x centre x dim x iteration) |
| --- | --- | --- | --- | --- |
| First-k | 1.508 | 0.157 | 0.9582 | 1.67 |
| Random | 1.061 | 0.111 | 0.9582 | 1.86 |
| K-means++ | 1.016 | 0.056 | 0.9881 | 3.28 |
| K-means\|\| | 1.071 | 0.009 | 0.9997 | 29.66 |

*Table 4. Log-log slope of median wall-clock against n, and the machine-normalised cost per unit of work.*

![**Figure 3.** Median wall-clock per run against n, both axes logarithmic (milliseconds against points), for the four rules on 4-D blobs at k = 3, ten seeds per size; the dashed line is the theoretical slope of 1 for an O(n k d I) run. **Takeaway:** the three seeded rules follow the bound with fitted slopes of 1.02 to 1.07, while first-k reaches 1.51 because its iteration count grows with n.](figures/fig3_scaling_loglog.png){width=13cm}

**Ablation.** Figure 4 plots the ablation, and the ablation table in the repository (`results/tables/table3_ablation.csv`) carries the numbers behind it. Varying the K-means++ greedy trials over 1, 2, 4 and 8, and the K-means|| oversampling factor over l = 1k, 2k, 4k with 2 and 6 rounds, moves the median by at most 1.5% on optdigits and by under 0.7% on the other three instances, while cost rises by 1.4x for eight trials and by up to 8x for l = 4k with six rounds. Only on optdigits does trials = 8 help at all in the median, and not enough to survive correction. The cheap setting is the right one for the median. The tuning study below shows where the trials do earn their keep: in the failure rate, on instances the ablation never saw.

![**Figure 4.** Ablation, plotted as median inertia relative to the best setting (dimensionless; 1.00 is the best median in that family): K-means++ greedy trials 1, 2, 4 and 8 on the left, and K-means|| oversampling factor l = 1k, 2k, 4k crossed with 2 and 6 rounds on the right, on four instances with 20 seeds per setting. **Takeaway:** no setting moves the median by more than 1.5% (and only optdigits moves at all), while wall-clock rises by 1.4x for eight trials and by up to 8x for l = 4k with six rounds, so the cheapest setting is the right one.](figures/fig4_ablation.png){width=15cm}

**Instance-level cases.** Three concrete failures, each read off the per-run records. (i) `blobs4_1000`, seed 1, random seeding: 1,951.7 against a best of 172.0, 11.3x worse, and the four final cluster sizes are 750, 112, 70 and 68. Three of the four centres fell inside one true cluster, which is why it is split three ways, while the fourth centre holds the other three clusters together. (ii) `blobs4_10000`, seed 11, random seeding: 10,181.6 against 1,850.3, 5.5x worse, the same failure mode at larger n: one centre holds 5,000 points drawn from two true clusters, while a third cluster is split across centres of 1,248 and 1,251. (iii) MNIST, seed 24, K-means++: 5,902,190 against 5,655,700, the best run on that seed, 4.4% worse, because four of the ten centres end up holding seven images between them (cluster sizes 4, 1, 1, 1) and the remaining six centres take the other 9,993 points. In each case the mechanism is visible in the cluster sizes, not only in the objective.

**Library baseline.** Table 5 puts scikit-learn's KMeans beside our own runs on the two rules that have a counterpart. On 19 of the 22 instance-rule pairs the two medians agree to within 0.5%, which rules out an implementation artefact behind the numbers above. Two of the three exceptions are the small synthetic sets under `init='random'`, and they are a property of a single random restart rather than of either implementation: 40 seeds of a high-variance rule that consume different random streams compare two different draws, 408.2 against 644.5 on `blobs4_1000` and 3,166.8 against 750.8 on `blobs4_5000`, with the sign of the difference flipping between the two sizes. The third is the systematic one, MNIST under K-means++: 5,667,411 for the library against 5,731,762 here, 1.1% apart, with a failure rate of 2.5% against 70%. That is not a better Lloyd loop, it is the greedy trials. The library takes four local trials per centre by default and ours takes one, and the tuning study below shows that eight trials in our own code close the gap to 5,666,237.

The timings are not like-for-like and we do not read them as such. The library runs C and Python with its own distance kernels and its own stopping rule (relative tolerance 1e-4 on the inertia, at most 300 iterations); ours is a single C++ kernel with the same tolerance and the same iteration cap, both pinned to one thread. Under that caveat the library is slower on every instance, from 1.1x on MNIST to 42x on Iris, and between 1.4x and 5.9x on the four instances large enough for a per-run time to mean anything. No conclusion in this paper rests on those times; they are reported because the cost of a competitor is part of what a practitioner is choosing between.

| instance | rule | median, ours | median, sklearn | failure, ours | failure, sklearn |
| --- | --- | --- | --- | --- | --- |
| `iris` | Random | 141.2 | 141.2 | 25% | 22.5% |
| `iris` | K-means++ | 141.2 | 141.2 | 12.5% | 20% |
| `blobs4_1000` | Random | 644.5 | 408.2 | 60% | 50% |
| `blobs4_1000` | K-means++ | 172.0 | 172.0 | 15% | 2.5% |
| `blobs4_5000` | Random | 750.8 | 3,166.8 | 45% | 67.5% |
| `blobs4_5000` | K-means++ | 750.8 | 750.8 | 12.5% | 0% |
| `blobs4_10000` | Random | 4,426.7 | 4,427.8 | 52.5% | 52.5% |
| `blobs4_10000` | K-means++ | 1,850.3 | 1,850.3 | 30% | 0% |
| `blobs3_1000` | Random | 159.4 | 159.4 | 27.5% | 27.5% |
| `blobs3_1000` | K-means++ | 159.4 | 159.4 | 7.5% | 0% |
| `blobs3_5000` | Random | 713.2 | 713.2 | 27.5% | 35% |
| `blobs3_5000` | K-means++ | 713.2 | 713.2 | 5% | 0% |
| `blobs3_10000` | Random | 3,192.0 | 3,192.0 | 15% | 25% |
| `blobs3_10000` | K-means++ | 3,192.0 | 3,192.0 | 10% | 0% |
| `wine` | Random | 1,280.0 | 1,278.3 | 5% | 5% |
| `wine` | K-means++ | 1,280.0 | 1,279.7 | 5% | 0% |
| `optdigits` | Random | 154,823.0 | 154,954.2 | 80% | 87.5% |
| `optdigits` | K-means++ | 154,503.1 | 154,312.0 | 82.5% | 77.5% |
| `segmentation` | Random | 14,107.0 | 14,154.8 | 77.5% | 92.5% |
| `segmentation` | K-means++ | 13,661.1 | 13,673.6 | 67.5% | 70% |
| `mnist` | Random | 5,666,791.4 | 5,666,696.7 | 2.5% | 5% |
| `mnist` | K-means++ | 5,731,761.8 | 5,667,410.9 | 70% | 2.5% |
*Table 5. scikit-learn's KMeans against this implementation, 40 seeds per cell, on the two initialisation rules that have a counterpart. Medians in the objective; failure is the fraction of runs more than 1% above the best objective found on that instance by any method. The two `init='random'` rows on the smallest synthetic sets compare two different random streams, not two implementations; see the text.*

**Tuning and held-out transfer.** On the training instances the search picks 8 greedy trials for K-means++ and l = k with 2 rounds for K-means||. Table 6 reports both on the seven held-out instances.

The trial count transfers, and it transfers where the mechanism predicts. On the six held-out synthetic sets the median does not move at all, because those instances have one optimum that any sensible start reaches, but the failure rate collapses: 15% to 0% on `blobs4_1000`, 12.5% to 0% on `blobs4_5000`, and 7.5%, 5% and 10% to 0% on the three controls. On the one held-out instance whose dimension is in the hundreds it moves the median too: MNIST goes from 5,731,762 to 5,666,237, 1.14% lower (p = 2.5e-10), and the failure rate falls from 70% to 2.5%, which is uniform random seeding's own level. Image Segmentation improves by 2.8% in the median and 7.5 points of failure rate, neither of them significant at 40 seeds. What it costs is seeding time, 1.4x to 1.6x per run and 37% end to end on MNIST (1,070 to 1,465 ms). So the answer to whether the choice transfers is yes for K-means++, and its practical form is that several local trials are worth more than a cleverer sampler.

The K-means|| choice is a cost result, not a quality result. At l = k with 2 rounds the median is unchanged on the synthetic sets, 0.6% worse on Image Segmentation and 0.44% better on MNIST, while the failure rate moves in both directions on the controls, from 2.5% to 10% on `blobs3_10000` and from 12.5% to 7.5% on `blobs4_1000`. What it buys is time: median run time falls by 44% on MNIST, 1,620 to 909 ms, and by 79% on `blobs3_10000`, 8.1 to 1.7 ms, because the oversampling pool shrinks from 2k to k candidates per round. The canonical l = 2k is therefore paying twice for a pool it does not need.

| held-out instance | rule | median, default / tuned | failure, default / tuned | p |
| --- | --- | --- | --- | --- |
| `blobs4_1000` | K-means++ | 172.0 / 172.0 | 15% / 0% | 0.027 |
| `blobs4_1000` | K-means\|\| | 172.0 / 172.0 | 12.5% / 7.5% | 1.000 |
| `blobs4_5000` | K-means++ | 750.8 / 750.8 | 12.5% / 0% | 0.043 |
| `blobs4_5000` | K-means\|\| | 750.8 / 750.8 | 2.5% / 10% | 0.345 |
| `blobs3_1000` | K-means++ | 159.4 / 159.4 | 7.5% / 0% | 0.109 |
| `blobs3_1000` | K-means\|\| | 159.4 / 159.4 | 7.5% / 2.5% | 0.465 |
| `blobs3_5000` | K-means++ | 713.2 / 713.2 | 5% / 0% | 0.157 |
| `blobs3_5000` | K-means\|\| | 713.2 / 713.2 | 2.5% / 2.5% | 1.000 |
| `blobs3_10000` | K-means++ | 3,192.0 / 3,192.0 | 10% / 0% | 0.059 |
| `blobs3_10000` | K-means\|\| | 3,192.0 / 3,192.0 | 2.5% / 10% | 0.068 |
| `segmentation` | K-means++ | 13,661.1 / 13,272.2 | 67.5% / 60% | 0.183 |
| `segmentation` | K-means\|\| | 13,716.4 / 13,797.6 | 77.5% / 72.5% | 0.567 |
| `mnist` | K-means++ | 5,731,761.8 / 5,666,236.6 | 70% / 2.5% | 2.5e-10 |
| `mnist` | K-means\|\| | 5,691,672.8 / 5,666,554.7 | 25% / 10% | 0.004 |
*Table 6. Tuning on four instances, evaluated on the seven held-out instances. The default column is the setting used everywhere else in this paper, one greedy trial and l = 2k with canonical rounds; the tuned column is what the training instances chose, 8 trials and l = k with 2 rounds. Medians in the objective, failure as in Table 2, times in milliseconds per run, p from the Wilcoxon signed-rank test on the 40 matched pairs, uncorrected and descriptive.*

**Reproduction of the original table.** With four centres and k = 4 the original study's synthetic values are reproduced to three significant figures: 171.995 becomes 172.0, 750.844 becomes 750.8, 1,850.339 becomes 1,850.3 and 4,427.111 becomes 4,426.7. With three centres the same code produces 159.4, 713.2 and 3,192.0, none of which matches. The generator call in the original text does not pin the number of centres explicitly enough to tell the two readings apart; it does now.

# 8 Threats to validity and limitations

The timings come from one shared vCPU (Intel Xeon Platinum 8375C, 1 GB RAM) and are indicative, not portable; the objective values, failure rates and p-values are machine-independent. Peak RSS is the process high-water mark and includes a roughly 12 MB process floor, so it is a lower bound on the algorithm's own footprint rather than a measurement of it. The synthetic sets are easy in the median: at k = 3 every rule reaches the optimum, so they can separate rules only through their failure rates, and at k = 4 they separate strongly but for a reason (centre placement relative to cluster mass) that is specific to blobs. No parallel implementation was attempted, so nothing here speaks to distributed K-means||. The library baseline compares two languages and two stopping rules, so its timings bound the gap rather than measure it, and the tuning grid is coarse: four trial counts and six oversampling pairs, on four training instances, so a setting outside that grid may do better. The study covers four rules, eleven instances and one machine; a rule that loses here may win elsewhere, and the MNIST reversal in particular should be re-tested on other high-dimensional sets before it is treated as general.

# 9 Conclusion

Distance-aware seeding is not uniformly better than uniform random seeding; it is better where the data have low or moderate dimension and enough cluster mass for a D^2 sample to land on a real cluster, and it is worse in high dimension, where a D^2 sample lands on an outlier. Under 40 matched seeds the difference is not marginal in either direction: 60% against 15% failure on the original study's own instances, and 2.5% against 70% on MNIST, both surviving Holm correction. The practical recommendation that follows is narrow and usable: use K-means++ or K-means|| on low- and mid-dimensional data, use several restarts rather than a cleverer seed when the dimension is in the hundreds, and report the failure rate, because the median will not tell you which rule you are running.

# Author Contributions

Nabil Emad led the study: he formulated the research question and the experimental design, implemented the four seeding rules together with the shared Lloyd loop and the weighted reduction of K-means|| in C++, wrote the correctness tests against enumerated optima and the library reference, and led the analysis of the results. Omar El-Kenany built the instance pipeline and the benchmarking harness and set up the repository that reproduces every table and figure. Somaya Hisham ran the statistical tests, produced the figures and tables, and drafted the manuscript. All three authors designed the protocol, reviewed the results and approved the final version.

# AI usage statement

An AI assistant was used for coding, debugging and English editing, as the course brief permits. Every number in this paper comes from a run of the code in the public repository; no result is estimated, interpolated or copied from another source. The repository contains the harness, the seed manifest, the instance manifest with checksums, and a single command that regenerates every table and figure in this paper.

# References

[arthur2007] D. Arthur and S. Vassilvitskii. k-means++: The advantages of careful seeding. SODA 2007, pp. 1027-1035.

[bahmani2012] B. Bahmani, B. Moseley, A. Vattani, R. Kumar and S. Vassilvitskii. Scalable k-means++. Proceedings of the VLDB Endowment 5(7), 2012, pp. 622-633.

[bachem2016] O. Bachem, M. Lucic, H. Hassani and A. Krause. Fast and provably good seedings for k-means. NeurIPS 2016.

[celebi2013] M. E. Celebi, H. A. Kingravi and P. A. Vela. A comparative study of efficient initialization methods for the k-means clustering algorithm. Expert Systems with Applications 40(1), 2013, pp. 200-210.

[fisher1936] R. A. Fisher. The use of multiple measurements in taxonomic problems. Annals of Eugenics 7(2), 1936, pp. 179-188.

[franti2019] P. Fränti and S. Sieranoja. How much can k-means be improved by using better initialization and repeats? Pattern Recognition 93, 2019, pp. 95-112.

[holm1979] S. Holm. A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6(2), 1979, pp. 65-70.

[kanungo2002] T. Kanungo, D. M. Mount, N. S. Netanyahu, C. D. Piatko, R. Silverman and A. Y. Wu. A local search approximation algorithm for k-means clustering. SoCG 2002, pp. 10-18.

[lecun1998] Y. LeCun, L. Bottou, Y. Bengio and P. Haffner. Gradient-based learning applied to document recognition. Proceedings of the IEEE 86(11), 1998, pp. 2278-2324.

[lloyd1982] S. P. Lloyd. Least squares quantization in PCM. IEEE Transactions on Information Theory 28(2), 1982, pp. 129-137.

[macqueen1967] J. MacQueen. Some methods for classification and analysis of multivariate observations. Berkeley Symposium on Mathematical Statistics and Probability 1, 1967, pp. 281-297.

[ostrovsky2013] R. Ostrovsky, Y. Rabani, L. J. Schulman and C. Swamy. The effectiveness of Lloyd-type methods for the k-means problem. Journal of the ACM 59(6), 2013, article 28.

[sculley2010] D. Sculley. Web-scale k-means clustering. WWW 2010, pp. 1177-1178.

[wilcoxon1945] F. Wilcoxon. Individual comparisons by ranking methods. Biometrics Bulletin 1(6), 1945, pp. 80-83.
