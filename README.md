# K-means seeding: a reproducible comparison of four initialisation strategies

This repository is the experimental study behind the paper *When Distance-Aware
Seeding Pays Off, and When It Reverses: A 2,800-run comparison of four K-means
initialisation strategies on synthetic and real instances*. It exists so that every
number in that paper can be regenerated from one command, on any machine, from
pinned inputs.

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
make all        # the full study: instances, 2,800 runs, every table and figure (~12 min on 1 core)
```

`make all` writes `results/raw_runs.csv` (1,760 timed runs), `results/scaling_runs.csv`
(240 runs), `results/ablation_runs.csv` (800 runs), `results/tables/*.csv` and
`results/figures/*.png`. `results/RESULTS.md` is generated from those tables. The
2,800 runs are the whole study: eleven instances x four strategies x 40 matched
seeds, plus the scaling and ablation sweeps.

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
scripts/make_results_md.py  results/RESULTS.md from the tables
paper/                      the paper: Markdown source, PDF, DOCX, LIPIcs sources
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
* No library baseline is timed: scikit-learn's KMeans is used only as a
  cross-check of the objective (`scripts/sklearn_check.py`), because its default
  settings (n_init, threads, tolerance) are not comparable to this harness.

## AI usage

The implementation, harness, tests and analysis scripts were written with an AI
assistant, as the course brief permits. Every reported number comes from a run of
the code in this repository; no result is estimated or copied from elsewhere.

## Licence

MIT, see `LICENSE`.
