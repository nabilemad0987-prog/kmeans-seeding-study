# Seed manifest

Every run in this study is identified by a single integer seed. Nothing else is random.

| Purpose | Values |
| --- | --- |
| Timed study seeds (`results/raw_runs.csv`) | `0 .. 39` (40 seeds per instance and strategy) |
| Scaling study seeds (`results/scaling_runs.csv`) | `0 .. 9` |
| Ablation seeds (`results/ablation_runs.csv`) | `0 .. 19` |
| Warm-up runs (discarded, not recorded) | `987654` |
| Synthetic instance generators | `random_state = 11, 12, 13` for n = 1,000 / 5,000 / 10,000; `random_state = 11` for the scaling sizes |
| MNIST stratified subset | `numpy.random.default_rng(2026)`, 1,000 images per digit |

## How the streams are matched

Each strategy is seeded with the same integer, and every strategy draws from one
`std::mt19937_64` seeded with that integer. The first draw is therefore identical
for every strategy, so seed *i* starts from the same point in every method and the
pair (method A, seed i) / (method B, seed i) is a paired observation. The
samplers then consume the stream differently, which is the point: the comparison
is between seeding rules given the same randomness, not between two re-seedings.

Seed *i* is reused across instances, so instance-to-instance differences are not
confounded with seed-to-seed differences.

## Re-deriving a single run

```
./bin_kmeans --data data/mnist.f32 --n 10000 --d 784 --k 10 \
             --strategy kmeanspp --seed 17
```

The printed JSON is exactly the row that appears in `results/raw_runs.csv` for
instance `mnist`, strategy `kmeanspp`, seed 17.
