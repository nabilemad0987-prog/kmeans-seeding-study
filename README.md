# K-means seeding: a reproducible comparison of four initialisation strategies

This repository is the experimental study behind the paper *When Distance-Aware
Seeding Pays Off, and When It Reverses: A 2,800-run comparison of four K-means
initialisation strategies on synthetic and real instances*. It exists so that every
number in that paper can be regenerated from one command, on any machine, from
pinned inputs.

**The paper and the presentation deck are in [`submission/`](submission/):**
`submission/paper.pdf` and `submission/deck.pdf`. Both are built from the sources
in this repository.

Four seeding strategies are compared under one implementation:

| id | strategy | what it does |
| --- | --- | --- |
| `firstk` | First-k | the first k points in file order (deterministic naive baseline) |
| `random` | Random | k distinct points drawn uniformly without replacement |
| `kmeanspp` | K-means++ | Arthur & Vassilvitskii D² sampling; `--trials T` gives the greedy variant |
| `kmeanspar` | K-means‖ | Bahmani et al.: O(log ψ) oversampling rounds with l = 2k, then the weighted reduction to k centres by weighted K-means++ |

Everything else is held fixed on purpose: one data layout (row-major `float32`),
one Lloyd loop, one compiler, one flag set, one convergence tolerance, no
parallelism, no restarts, one process per run.

## Quick start

```bash
make quick      # compile, run the correctness tests, do one Iris comparison (~5 s)
make all        # everything: instances, 4,800 runs, every table and figure (~19 min on 1 core)
```

`make all` writes `results/raw_runs.csv` (1,760 timed runs), `results/scaling_runs.csv`
(240 runs), `results/ablation_runs.csv` (800 runs), `results/sklearn_runs.csv`
(880 library fits), `results/tuning_runs.csv` (1,120 tuning runs),
`results/tables/*.csv` and `results/figures/*.png`. `results/RESULTS.md` is
generated from those tables. The 2,800 runs of the main study are eleven instances
x four strategies x 40 matched seeds, plus the scaling and ablation sweeps; the
other 2,000 belong to the two experiments described under *Library baseline and
parameter tuning*.

## What is measured

Per run: final objective (inertia, recomputed in `float64` from the final centres),
Lloyd iterations, wall-clock time for seeding + Lloyd (data loading excluded), and
process peak RSS.

Per (instance, strategy) cell, over 40 matched seeds: median, Q1, Q3, IQR, minimum,
maximum, the fraction of runs within 1% of the best objective found on that
instance, the failure rate (runs more than 1% above the best), the empty-cluster
rate, median wall-clock and median iteration count.

Statistics: Wilcoxon signed-rank, paired by seed, for all six pairwise strategy
comparisons on each instance, Holm-corrected within the instance's family of six,
and again across all 66 comparisons at once (eleven instances x six pairs,
`results/tables/table2_wilcoxon.csv`).

## Library baseline and parameter tuning

Two further experiments, reported separately from the main study.

**Library baseline.** `scripts/sklearn_baseline.py` times scikit-learn's `KMeans`
on the same eleven instances and the same 40 seeds, for `init='random'` and
`init='k-means++'`, with `n_init=1`, `max_iter=300`, `tol=1e-4` and a single
thread (`threadpoolctl`), one discarded warm-up fit per (instance, rule), 880 fits
in total. `scripts/analyze_baseline.py` writes `results/tables/table7_sklearn.csv`.
The two medians agree to within 0.5% on 19 of the 22 instance-rule pairs. The
library is slower on every instance, by 1.1x on MNIST and 42x on Iris. This is
not a like-for-like timing comparison: two languages, two convergence rules and
two code paths, so the wall clock bounds the gap rather than measuring it.

**Parameter tuning.** `scripts/tuning.py` chooses the K-means++ greedy trial count
and the K-means|| oversampling factor and round count on a training set of four
instances (iris, blobs4_10000, wine, optdigits) and reports them on the seven
held-out instances (blobs4_1000/5000, blobs3_1000/5000/10000, segmentation, mnist),
40 seeds each, warm-up discarded, 1,120 runs. The training set alone picks 8
greedy trials and l = k with 2 rounds; `results/tables/table6_tuning.csv` holds the
held-out comparison. Eight trials takes the failure rate to zero on all six
held-out synthetic sets, moves the MNIST median from 5,731,762 to 5,666,237 and
its failure rate from 70% to 2.5%, and costs 1.4x to 1.6x the seeding time.
l = k with 2 rounds leaves the synthetic medians unchanged and cuts MNIST run time
by 44%. The scripts are resumable (`scripts/tuning.py runs --budget N`).

## Instances

`data/manifest.json` records, for every instance, its shape, k, source URL, a
SHA-256 of the raw download and the exact preprocessing.

| instance | n | d | k | source |
| --- | --- | --- | --- | --- |
| iris | 150 | 4 | 3 | UCI Iris |
| blobs4_1000 / 5000 / 10000 | 1k / 5k / 10k | 4 | 4 | `make_blobs(n_samples=n, centers=4, cluster_std=1.2, random_state=11/12/13)`, standardised: the main synthetic sets |
| blobs3_1000 / 5000 / 10000 | 1k / 5k / 10k | 4 | 3 | `make_blobs(n_samples=n, centers=3, cluster_std=1.2, random_state=11/12/13)`, standardised: a three-centre control, not the original study's sets |
| wine | 178 | 13 | 3 | UCI Wine |
| optdigits | 3,823 | 64 | 10 | UCI Optical Digits, training split |
| segmentation | 2,310 | 19 | 7 | UCI Image Segmentation, train + test |
| mnist | 10,000 | 784 | 10 | MNIST training set, 1,000 images per digit |

All instances are z-scored per feature. `scripts/build_instances.py` downloads
nothing: it reads `data/raw/` (fetch it with `scripts/fetch_raw.sh`) and writes
`data/*.f32`.

## Layout

```
src/kmeans.cpp              the whole implementation: seeding, Lloyd, CLI, JSON output
tests/test_correctness.py   enumerated optima, independent objective recomputation, determinism
scripts/build_instances.py  raw -> float32, with the manifest
scripts/fetch_raw.sh        downloads the public datasets into data/raw/
scripts/run_all.py          the harness (smoke / main / scaling / ablation)
scripts/analyze.py          tables, statistics, figures
scripts/sklearn_baseline.py scikit-learn KMeans timed on the same instances and seeds
scripts/analyze_baseline.py the library-baseline table (table7)
scripts/tuning.py           tuning on four instances, reported on the other seven
scripts/make_paper_tables.py paper tables 5 and 6 from the result CSVs
scripts/make_results_md.py  results/RESULTS.md from the tables
paper/                      the paper: Markdown source, PDF, DOCX, LIPIcs sources
submission/                 the paper PDF and the deck PDF, as submitted
SEEDS.md                    seed manifest and how streams are matched
results/                    every number the paper reports
```

## Pinned environment

| item | value |
| --- | --- |
| OS | Ubuntu 22.04 (container) |
| CPU | Intel Xeon Platinum 8375C @ 2.90 GHz, 1 vCPU, 1 GB RAM |
| compiler | g++ (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 |
| flags | `-O3 -std=c++17 -march=native -Wall -Wextra` |
| Python | 3.10.12 |
| numpy / scipy / pandas / matplotlib / scikit-learn | 2.2.6 / 1.15.3 / 2.3.3 / 3.10.9 / 1.7.2 |

Timings are wall-clock on one shared vCPU and are therefore indicative, not
portable. The objective values and failure rates are exact integers-of-runs
statistics and do not depend on the machine.

## Correctness before timing

`tests/test_correctness.py` runs before any timing result is trusted:

1. on two tiny instances the global optimum is computed by exhaustive enumeration,
   and the best of 80 runs must reach it (on the 1-D instance every single run must);
2. the reported objective is recomputed independently in numpy `float64` from the
   centres the binary dumps, and cluster sizes must sum to n;
3. the same command twice must give identical inertia and iteration count;
4. the vectorised assignment kernel must agree with the exact `float64` kernel;
5. K-means++ and K-means‖ must never emit duplicate centres.

## Known limitations

* Single core, single machine, no thread-level parallelism: timings include no
  speedup and the K-means‖ variant here is the sequential algorithm.
* Peak RSS is the process high-water mark, which includes a fixed ~12 MB process
  baseline; it is a floor on memory, not a measurement of the algorithm alone.
* The synthetic blobs are easy. On the three-centre control every strategy reaches the
  same objective, so that set separates nothing. On the four-centre sets the rules
  separate in the median at n = 1,000 and in the failure rate at all three sizes.
* `firstk` is deterministic, so its IQR is zero by construction and it cannot be
  paired meaningfully with the randomised strategies; its Wilcoxon rows compare one
  constant against 40 draws.
* The library baseline compares two languages and two stopping rules, so its
  timings bound the gap rather than measure it; only the objective is comparable.
* The tuning grid is coarse: four trial counts and six oversampling settings,
  chosen on four training instances, so a setting outside that grid may do better.

## AI usage

The implementation, harness, tests and analysis scripts were written with an AI
assistant, as the course brief permits. Every reported number comes from a run of
the code in this repository; no result is estimated or copied from elsewhere.

## Licence

MIT, see `LICENSE`.
