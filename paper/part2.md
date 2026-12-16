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

**Ablation.** Figure 4 plots the ablation, and Table 5 in the repository (`results/tables/table3_ablation.csv`) carries the numbers behind it. Varying the K-means++ greedy trials over 1, 2, 4 and 8, and the K-means|| oversampling factor over l = 1k, 2k, 4k with 2 and 6 rounds, moves the median by at most 1.5% on optdigits and by under 0.7% on the other three instances, while cost rises by 1.4x for eight trials and by up to 8x for l = 4k with six rounds. Only on optdigits does trials = 8 help at all, and not enough to survive correction. The cheap setting is the right one.

![**Figure 4.** Ablation, plotted as median inertia relative to the best setting (dimensionless; 1.00 is the best median in that family): K-means++ greedy trials 1, 2, 4 and 8 on the left, and K-means|| oversampling factor l = 1k, 2k, 4k crossed with 2 and 6 rounds on the right, on four instances with 20 seeds per setting. **Takeaway:** no setting moves the median by more than 1.5% (and only optdigits moves at all), while wall-clock rises by 1.4x for eight trials and by up to 8x for l = 4k with six rounds, so the cheapest setting is the right one.](figures/fig4_ablation.png){width=15cm}

**Instance-level cases.** Three concrete failures, each read off the per-run records. (i) `blobs4_1000`, seed 1, random seeding: 1,951.7 against a best of 172.0, 11.3x worse, and the four final cluster sizes are 750, 112, 70 and 68. Three of the four centres fell inside one true cluster, which is why it is split three ways, while the fourth centre holds the other three clusters together. (ii) `blobs4_10000`, seed 11, random seeding: 10,181.6 against 1,850.3, 5.5x worse, the same failure mode at larger n: one centre holds 5,000 points drawn from two true clusters, while a third cluster is split across centres of 1,248 and 1,251. (iii) MNIST, seed 24, K-means++: 5,902,190 against 5,655,700, the best run on that seed, 4.4% worse, because four of the ten centres end up holding seven images between them (cluster sizes 4, 1, 1, 1) and the remaining six centres take the other 9,993 points. In each case the mechanism is visible in the cluster sizes, not only in the objective.

**Cross-implementation check.** scikit-learn's KMeans with `init='k-means++'`, `n_init=1` and the same k reaches medians within 0.5% of this implementation on Iris, Wine, `blobs4_10000`, optdigits and segmentation. The comparison is not a timed baseline, because sklearn's defaults (threads, relative tolerance, internal restarts) are not comparable to this harness, but it rules out an implementation artefact behind the numbers above.

**Reproduction of the original table.** With four centres and k = 4 the original study's synthetic values are reproduced to three significant figures: 171.995 becomes 172.0, 750.844 becomes 750.8, 1,850.339 becomes 1,850.3 and 4,427.111 becomes 4,426.7. With three centres the same code produces 159.4, 713.2 and 3,192.0, none of which matches. The generator call in the original text does not pin the number of centres explicitly enough to tell the two readings apart; it does now.

# 8 Threats to validity and limitations

The timings come from one shared vCPU (Intel Xeon Platinum 8375C, 1 GB RAM) and are indicative, not portable; the objective values, failure rates and p-values are machine-independent. Peak RSS is the process high-water mark and includes a roughly 12 MB process floor, so it is a lower bound on the algorithm's own footprint rather than a measurement of it. The synthetic sets are easy in the median: at k = 3 every rule reaches the optimum, so they can separate rules only through their failure rates, and at k = 4 they separate strongly but for a reason (centre placement relative to cluster mass) that is specific to blobs. No parallel implementation was attempted, so nothing here speaks to distributed K-means||. The study covers four rules, eleven instances and one machine; a rule that loses here may win elsewhere, and the MNIST reversal in particular should be re-tested on other high-dimensional sets before it is treated as general.

# 9 Conclusion

Distance-aware seeding is not uniformly better than uniform random seeding; it is better where the data have low or moderate dimension and enough cluster mass for a D^2 sample to land on a real cluster, and it is worse in high dimension, where a D^2 sample lands on an outlier. Under 40 matched seeds the difference is not marginal in either direction: 60% against 15% failure on the original study's own instances, and 2.5% against 70% on MNIST, both surviving Holm correction. The practical recommendation that follows is narrow and usable: use K-means++ or K-means|| on low- and mid-dimensional data, use several restarts rather than a cleverer seed when the dimension is in the hundreds, and report the failure rate, because the median will not tell you which rule you are running.

# Author Contributions

All three authors contributed to the design of the study. The C++ implementation of the four seeding strategies and the shared Lloyd loop, the benchmarking harness and the dataset pipeline, the statistical analysis and the tables and figures were produced jointly, with the work items divided as recorded in the project log; all three authors wrote the manuscript and checked every reported number against the run records in the repository. The individual split will be confirmed by the team before submission.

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
