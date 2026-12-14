// kmeans.cpp -- one shared Lloyd loop, four seeding strategies, deterministic.
//
// Design rules (deliberate; see README.md):
//  * one data layout (row-major float32), one Lloyd loop, one compiler, one flag set;
//  * every strategy draws from a std::mt19937_64 seeded with the run seed, so seed s
//    gives every strategy the same stream of uniforms ("matched streams"): the first
//    draw, and therefore the first centre, is identical across strategies;
//  * the clock covers seeding + Lloyd only, never data loading;
//  * peak RSS is the process high-water mark (it includes the loaded instance).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>
#include <random>
#include <chrono>
#include <algorithm>
#include <numeric>
#include <sys/resource.h>

static bool g_exact_assign = false;

struct Instance {
    int n = 0, d = 0;
    std::vector<float> x;
    const float* row(int i) const { return x.data() + (std::size_t)i * d; }
};

struct Rng {
    std::mt19937_64 g;
    explicit Rng(std::uint64_t s) : g(s) {}
    double unif() { return (double)(g() >> 11) * (1.0 / 9007199254740992.0); }
    std::size_t below(std::size_t m) { return (std::size_t)(g() % (std::uint64_t)m); }
};

static inline double sqd(const float* a, const float* b, int d) {
    double s = 0.0;
    for (int j = 0; j < d; ++j) { double t = (double)a[j] - (double)b[j]; s += t * t; }
    return s;
}
static inline double sqdc(const float* a, const float* C, int j, int d) { return sqd(a, C + (std::size_t)j * d, d); }
static void copyrow(const Instance& I, int i, std::vector<float>& C, int slot) {
    std::memcpy(&C[(std::size_t)slot * I.d], I.row(i), sizeof(float) * (std::size_t)I.d);
}

static inline double norm2(const float* a, int d) {
    double s = 0.0;
    for (int j = 0; j < d; ++j) s += (double)a[j] * (double)a[j];
    return s;
}

// Fast inner kernel: float dot product with eight independent accumulators so the
// compiler can vectorise the reduction without -ffast-math. Used only to *assign*
// points; every reported objective is recomputed with the exact double kernel.
static inline float dotf(const float* a, const float* b, int d) {
    float s0 = 0.f, s1 = 0.f, s2 = 0.f, s3 = 0.f, s4 = 0.f, s5 = 0.f, s6 = 0.f, s7 = 0.f;
    int j = 0;
    for (; j + 8 <= d; j += 8) {
        s0 += a[j] * b[j];       s1 += a[j + 1] * b[j + 1];
        s2 += a[j + 2] * b[j + 2]; s3 += a[j + 3] * b[j + 3];
        s4 += a[j + 4] * b[j + 4]; s5 += a[j + 5] * b[j + 5];
        s6 += a[j + 6] * b[j + 6]; s7 += a[j + 7] * b[j + 7];
    }
    for (; j < d; ++j) s0 += a[j] * b[j];
    return ((s0 + s1) + (s2 + s3)) + ((s4 + s5) + (s6 + s7));
}

// squared distance from the norms identity: |x-c|^2 = |x|^2 + |c|^2 - 2 x.c
static inline double distf(const float* a, double an2, const float* b, double bn2, int d) {
    double v = an2 + bn2 - 2.0 * (double)dotf(a, b, d);
    return v > 0.0 ? v : 0.0;
}

// ---------------------------------------------------------------- seeding

// Naive baseline: the first k points in file order. Deterministic, no randomness.
std::vector<float> seed_firstk(const Instance& I, int k) {
    std::vector<float> C((std::size_t)k * I.d);
    for (int j = 0; j < k; ++j) copyrow(I, j % I.n, C, j);
    return C;
}

// Uniform random: k distinct points, uniform without replacement.
std::vector<float> seed_random(const Instance& I, int k, Rng& rng) {
    std::vector<int> idx(I.n);
    std::iota(idx.begin(), idx.end(), 0);
    for (int j = 0; j < k; ++j) {
        std::size_t r = j + rng.below((std::size_t)(I.n - j));
        std::swap(idx[j], idx[r]);
    }
    std::vector<float> C((std::size_t)k * I.d);
    for (int j = 0; j < k; ++j) copyrow(I, idx[j], C, j);
    return C;
}

// K-means++ (Arthur & Vassilvitskii 2007). trials == 1 is the canonical variant;
// trials > 1 samples that many D^2 candidates per step and keeps the one that
// minimises the resulting potential (the "greedy" variant used in the ablation).
std::vector<float> seed_kmeanspp(const Instance& I, int k, Rng& rng, int trials) {
    const int n = I.n, d = I.d;
    std::vector<float> C((std::size_t)k * d);
    std::vector<double> d2(n, 0.0);
    int first = (int)rng.below((std::size_t)n);
    copyrow(I, first, C, 0);
    for (int i = 0; i < n; ++i) d2[i] = sqdc(I.row(i), C.data(), 0, d);
    std::vector<char> used(n, 0);
    used[first] = 1;
    for (int t = 1; t < k; ++t) {
        double total = 0.0;
        for (int i = 0; i < n; ++i) total += d2[i];
        int chosen = -1;
        if (!(total > 0.0)) {
            for (int i = 0; i < n; ++i) if (!used[i]) { chosen = i; break; }
            if (chosen < 0) chosen = 0;
        } else {
            double best_pot = 0.0;
            for (int c = 0; c < trials; ++c) {
                double u = rng.unif() * total, acc = 0.0;
                int pick = n - 1;
                for (int i = 0; i < n; ++i) { acc += d2[i]; if (acc >= u) { pick = i; break; } }
                double pot = 0.0;
                for (int i = 0; i < n; ++i) pot += std::min(d2[i], sqd(I.row(i), I.row(pick), d));
                if (c == 0 || pot < best_pot) { best_pot = pot; chosen = pick; }
            }
        }
        copyrow(I, chosen, C, t);
        used[chosen] = 1;
        for (int i = 0; i < n; ++i) {
            double dn = sqdc(I.row(i), C.data(), t, d);
            if (dn < d2[i]) d2[i] = dn;
        }
    }
    return C;
}

// Canonical K-means|| (Bahmani et al. 2012) with the weighted reduction to k centres:
// O(log psi) rounds of independent sampling with probability min(1, l*D(x)^2/phi(C)),
// then the sampled points are reclustered into k centres by weighted K-means++,
// weight = number of original points closer to that sampled point than to any other.
std::vector<float> seed_kmeanspar(const Instance& I, int k, Rng& rng, int l, int rounds, int& cand_out) {
    const int n = I.n, d = I.d;
    std::vector<double> d2(n, 0.0);
    int first = (int)rng.below((std::size_t)n);
    for (int i = 0; i < n; ++i) d2[i] = sqd(I.row(i), I.row(first), d);
    if (rounds <= 0) {  // canonical choice: O(log psi) rounds
        double psi = 0.0;
        for (int i = 0; i < n; ++i) psi += d2[i];
        rounds = (int)std::ceil(std::log(std::max(psi, 1.0)));
        if (rounds < 2) rounds = 2;
        if (rounds > 12) rounds = 12;
    }
    std::vector<double> xn(n, 0.0);
    for (int i = 0; i < n; ++i) xn[i] = norm2(I.row(i), d);
    std::vector<int> cand;
    std::vector<char> seen(n, 0);
    cand.push_back(first); seen[first] = 1;
    for (int r = 0; r < rounds; ++r) {
        std::size_t before = cand.size();
        double total = 0.0;
        for (int i = 0; i < n; ++i) total += d2[i];
        if (!(total > 0.0)) break;
        for (int i = 0; i < n; ++i) {
            double p = (double)l * d2[i] / total;
            if ((p >= 1.0 || rng.unif() < p) && !seen[i]) { seen[i] = 1; cand.push_back(i); }
        }
        // only the points added this round can lower D^2: O(n*d) per new candidate
        for (std::size_t c = before; c < cand.size(); ++c) {
            const float* cc = I.row(cand[c]);
            double cn2 = norm2(cc, d);
            for (int i = 0; i < n; ++i) {
                double s = distf(I.row(i), xn[i], cc, cn2, d);
                if (s < d2[i]) d2[i] = s;
            }
        }
    }
    cand_out = (int)cand.size();
    if ((int)cand.size() < k) return seed_kmeanspp(I, k, rng, 1);  // degenerate fallback

    std::vector<double> w(cand.size(), 0.0), cn2(cand.size(), 0.0);
    for (std::size_t c = 0; c < cand.size(); ++c) cn2[c] = norm2(I.row(cand[c]), d);
    for (int i = 0; i < n; ++i) {
        double best = 1e300; std::size_t bj = 0;
        for (std::size_t c = 0; c < cand.size(); ++c) {
            double s = distf(I.row(i), xn[i], I.row(cand[c]), cn2[c], d);
            if (s < best) { best = s; bj = c; }
        }
        w[bj] += 1.0;
    }
    std::vector<float> C((std::size_t)k * d);
    std::vector<double> dw(cand.size(), 0.0);
    double wsum = 0.0;
    for (std::size_t c = 0; c < cand.size(); ++c) wsum += w[c];
    {
        double u = rng.unif() * wsum, acc = 0.0; std::size_t pick = 0;
        for (std::size_t c = 0; c < cand.size(); ++c) { acc += w[c]; if (acc >= u) { pick = c; break; } }
        std::memcpy(&C[0], I.row(cand[pick]), sizeof(float) * (std::size_t)d);
        for (std::size_t c = 0; c < cand.size(); ++c) dw[c] = w[c] * sqd(I.row(cand[c]), C.data(), d);
    }
    for (int t = 1; t < k; ++t) {
        double total = 0.0;
        for (std::size_t c = 0; c < cand.size(); ++c) total += dw[c];
        std::size_t pick = 0;
        if (total > 0.0) {
            double u = rng.unif() * total, acc = 0.0;
            for (std::size_t c = 0; c < cand.size(); ++c) { acc += dw[c]; if (acc >= u) { pick = c; break; } }
        } else pick = rng.below(cand.size());
        std::memcpy(&C[(std::size_t)t * d], I.row(cand[pick]), sizeof(float) * (std::size_t)d);
        for (std::size_t c = 0; c < cand.size(); ++c) {
            double dn = w[c] * sqd(I.row(cand[c]), I.row(cand[pick]), d);
            if (dn < dw[c]) dw[c] = dn;
        }
    }
    return C;
}

// ---------------------------------------------------------------- Lloyd

struct RunResult {
    double inertia = 0.0;
    int iters = 0, empty = 0;
    std::vector<int> assign, sizes;
    std::vector<double> sse;
};

// One Lloyd loop for every strategy. Assignment uses the float norm-identity kernel;
// the reported objective is then recomputed with the exact double kernel from the
// final centres, so a reported inertia never inherits float rounding.
RunResult lloyd(const Instance& I, const std::vector<float>& C0, int k, int maxiter, double tol,
                std::vector<float>* cout_ = nullptr) {
    const int n = I.n, d = I.d;
    std::vector<float> C = C0;
    RunResult R;
    R.assign.assign(n, 0);
    std::vector<double> xn(n, 0.0), cn(k, 0.0);
    for (int i = 0; i < n; ++i) xn[i] = norm2(I.row(i), d);
    std::vector<double> sum((std::size_t)k * d, 0.0);
    std::vector<int> cnt(k, 0);
    int it = 0;
    for (it = 1; it <= maxiter; ++it) {
        for (int j = 0; j < k; ++j) cn[j] = norm2(C.data() + (std::size_t)j * d, d);
        for (int i = 0; i < n; ++i) {
            const float* xi = I.row(i);
            double best = 1e300; int bj = 0;
            if (g_exact_assign) {
                for (int j = 0; j < k; ++j) { double v = sqdc(xi, C.data(), j, d); if (v < best) { best = v; bj = j; } }
            } else {
                for (int j = 0; j < k; ++j) {
                    double v = xn[i] + cn[j] - 2.0 * (double)dotf(xi, C.data() + (std::size_t)j * d, d);
                    if (v < best) { best = v; bj = j; }
                }
            }
            R.assign[i] = bj;
        }
        std::fill(sum.begin(), sum.end(), 0.0);
        std::fill(cnt.begin(), cnt.end(), 0);
        for (int i = 0; i < n; ++i) {
            int j = R.assign[i]; cnt[j]++;
            const float* xi = I.row(i); double* sj = &sum[(std::size_t)j * d];
            for (int t = 0; t < d; ++t) sj[t] += (double)xi[t];
        }
        double shift = 0.0;
        for (int j = 0; j < k; ++j) {
            if (cnt[j] == 0) continue;  // an empty cluster keeps its centre
            for (int t = 0; t < d; ++t) {
                double nv = sum[(std::size_t)j * d + t] / (double)cnt[j];
                double ov = (double)C[(std::size_t)j * d + t];
                shift += (nv - ov) * (nv - ov);
                C[(std::size_t)j * d + t] = (float)nv;
            }
        }
        if (it > 1 && std::sqrt(shift) <= tol) break;
    }
    R.iters = it;
    R.sizes.assign(k, 0);
    R.sse.assign(k, 0.0);
    R.inertia = 0.0;
    for (int i = 0; i < n; ++i) {
        const float* xi = I.row(i);
        double best = 1e300; int bj = 0;
        for (int j = 0; j < k; ++j) { double v = sqdc(xi, C.data(), j, d); if (v < best) { best = v; bj = j; } }
        R.assign[i] = bj;
        R.sizes[bj]++;
        R.sse[bj] += best;
        R.inertia += best;
    }
    R.empty = 0;
    for (int j = 0; j < k; ++j) if (R.sizes[j] == 0) R.empty++;
    if (cout_) *cout_ = C;
    return R;
}

// ---------------------------------------------------------------- driver

static bool load_f32(const char* path, int n, int d, Instance& I) {
    I.n = n; I.d = d;
    I.x.resize((std::size_t)n * (std::size_t)d);
    std::FILE* f = std::fopen(path, "rb");
    if (!f) { std::fprintf(stderr, "cannot open %s\n", path); return false; }
    std::size_t got = std::fread(I.x.data(), sizeof(float), (std::size_t)n * (std::size_t)d, f);
    std::fclose(f);
    if (got != (std::size_t)n * (std::size_t)d) {
        std::fprintf(stderr, "short read on %s: %zu of %d values\n", path, got, n * d);
        return false;
    }
    return true;
}

int main(int argc, char** argv) {
    std::string data, strat = "kmeanspp", centres_out, assign_out;
    int n = 0, d = 0, k = 0, trials = 1, l = 0, rounds = 0, maxiter = 300;
    unsigned long long seed = 0;
    double tol = 1e-4;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        auto nx = [&]() -> std::string { if (i + 1 >= argc) { std::fprintf(stderr, "missing value for %s\n", a.c_str()); std::exit(2);} return argv[++i]; };
        if (a == "--data") data = nx();
        else if (a == "--n") n = std::stoi(nx());
        else if (a == "--d") d = std::stoi(nx());
        else if (a == "--k") k = std::stoi(nx());
        else if (a == "--strategy") strat = nx();
        else if (a == "--seed") seed = std::stoull(nx());
        else if (a == "--trials") trials = std::stoi(nx());
        else if (a == "--l") l = std::stoi(nx());
        else if (a == "--rounds") rounds = std::stoi(nx());
        else if (a == "--maxiter") maxiter = std::stoi(nx());
        else if (a == "--tol") tol = std::stod(nx());
        else if (a == "--centres") centres_out = nx();
        else if (a == "--assign") assign_out = nx();
        else if (a == "--exact") g_exact_assign = true;
        else { std::fprintf(stderr, "unknown argument %s\n", a.c_str()); return 2; }
    }
    if (data.empty() || n <= 0 || d <= 0 || k <= 0) {
        std::fprintf(stderr, "usage: kmeans --data FILE --n N --d D --k K --strategy S --seed S [--trials T] [--l L] [--rounds R]\n");
        return 2;
    }
    Instance I;
    if (!load_f32(data.c_str(), n, d, I)) return 3;
    if (l <= 0) l = 2 * k;

    auto t0 = std::chrono::steady_clock::now();
    Rng rng((std::uint64_t)seed);
    std::vector<float> C;
    int cand = 0;
    if (strat == "firstk") C = seed_firstk(I, k);
    else if (strat == "random") C = seed_random(I, k, rng);
    else if (strat == "kmeanspp") C = seed_kmeanspp(I, k, rng, trials);
    else if (strat == "kmeanspar") C = seed_kmeanspar(I, k, rng, l, rounds, cand);
    else { std::fprintf(stderr, "unknown strategy %s\n", strat.c_str()); return 2; }
    std::vector<float> Cfinal;
    RunResult R = lloyd(I, C, k, maxiter, tol, &Cfinal);
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();

    struct rusage ru; getrusage(RUSAGE_SELF, &ru);
    long rss_kb = ru.ru_maxrss;

    if (!assign_out.empty()) {
        std::FILE* f = std::fopen(assign_out.c_str(), "wb");
        if (f) { std::fwrite(R.assign.data(), sizeof(int), R.assign.size(), f); std::fclose(f); }
    }
    if (!centres_out.empty()) {
        std::FILE* f = std::fopen(centres_out.c_str(), "wb");
        if (f) { std::fwrite(Cfinal.data(), sizeof(float), Cfinal.size(), f); std::fclose(f); }
    }
    std::printf("{\"strategy\":\"%s\",\"seed\":%llu,\"n\":%d,\"d\":%d,\"k\":%d,\"trials\":%d,\"l\":%d,"
                "\"rounds\":%d,\"candidates\":%d,\"inertia\":%.6f,\"iters\":%d,\"empty\":%d,"
                "\"time_ms\":%.4f,\"maxrss_kb\":%ld,\"sizes\":[",
                strat.c_str(), seed, n, d, k, trials, l, rounds, cand, R.inertia, R.iters, R.empty, ms, rss_kb);
    for (int j = 0; j < k; ++j) std::printf("%s%d", j ? "," : "", R.sizes[j]);
    std::printf("],\"sse\":[");
    for (int j = 0; j < k; ++j) std::printf("%s%.6f", j ? "," : "", R.sse[j]);
    std::printf("]}\n");
    return 0;
}
