#!/usr/bin/env python3
"""Build every instance used in the study as raw little-endian float32 (row-major).

Sources are recorded in data/manifest.json together with a sha256 of each raw file,
the exact preprocessing, and the value of k. Nothing is sampled at run time: the
harness reads these files.

  python3 scripts/build_instances.py
"""
import gzip, hashlib, json, os, struct
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data")
os.makedirs(OUT, exist_ok=True)
MAN = {}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def standardise(X):
    X = np.asarray(X, dtype=np.float64)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0
    return ((X - mu) / sd).astype(np.float32)


def save(name, X, k, source, preprocessing, notes=""):
    X = np.ascontiguousarray(X, dtype=np.float32)
    path = os.path.join(OUT, name + ".f32")
    X.tofile(path)
    MAN[name] = dict(n=int(X.shape[0]), d=int(X.shape[1]), k=int(k), file=name + ".f32",
                     source=source, preprocessing=preprocessing, notes=notes)
    print(f"{name:16s} n={X.shape[0]:6d} d={X.shape[1]:4d} k={k}")


# ---- Iris -------------------------------------------------------------------
rows = []
with open(os.path.join(RAW, "iris.data")) as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        parts = line.split(",")
        rows.append([float(v) for v in parts[:4]])
X = np.array(rows)
save("iris", standardise(X), 3,
     "https://archive.ics.uci.edu/ml/machine-learning-databases/iris/iris.data (UCI Iris, sha256 " + sha256(os.path.join(RAW, "iris.data")) + ")",
     "4 numeric features kept, class column dropped, per-feature z-score")

# ---- synthetic blobs (his three, plus scaling sizes) ------------------------
from sklearn.datasets import make_blobs
# blobs4_*: four generating centres and k = 4, which is what the draft paper specifies.
for n, rs in [(1000, 11), (5000, 12), (10000, 13)]:
    Xb, _ = make_blobs(n_samples=n, n_features=4, centers=4, cluster_std=1.2,
                       random_state=rs, shuffle=True)
    save(f"blobs4_{n}", standardise(Xb), 4,
         f"sklearn.datasets.make_blobs(n_samples={n}, n_features=4, centers=4, cluster_std=1.2, random_state={rs}, shuffle=True)",
         "per-feature z-score", "four generating centres and k=4, matching the draft paper")
# blobs3_*: the same recipe with three centres and k = 3, kept as a control.
for n, rs in [(1000, 11), (5000, 12), (10000, 13)]:
    Xb, _ = make_blobs(n_samples=n, n_features=4, centers=3, cluster_std=1.2,
                       random_state=rs, shuffle=True)
    save(f"blobs3_{n}", standardise(Xb), 3,
         f"sklearn.datasets.make_blobs(n_samples={n}, n_features=4, centers=3, cluster_std=1.2, random_state={rs}, shuffle=True)",
         "per-feature z-score", "three generating centres and k=3 (control)")
for n in (2000, 20000, 40000):
    Xb, _ = make_blobs(n_samples=n, n_features=4, centers=3, cluster_std=1.2,
                       random_state=11, shuffle=True)
    save(f"scaling_{n}", standardise(Xb), 3,
         f"make_blobs(n_samples={n}, n_features=4, centers=3, cluster_std=1.2, random_state=11, shuffle=True)",
         "per-feature z-score", "scaling study only")

# ---- Wine -------------------------------------------------------------------
X = np.loadtxt(os.path.join(RAW, "wine.data"), delimiter=",")
save("wine", standardise(X[:, 1:]), 3,
     "https://archive.ics.uci.edu/ml/machine-learning-databases/wine/wine.data (UCI Wine, sha256 " + sha256(os.path.join(RAW, "wine.data")) + ")",
     "cultivar column dropped, 13 features, per-feature z-score")

# ---- Optical digits (UCI) ---------------------------------------------------
X = np.loadtxt(os.path.join(RAW, "optdigits.tra"), delimiter=",")
save("optdigits", standardise(X[:, :64]), 10,
     "https://archive.ics.uci.edu/ml/machine-learning-databases/optdigits/optdigits.tra (UCI Optical Recognition of Handwritten Digits, training split, sha256 " + sha256(os.path.join(RAW, "optdigits.tra")) + ")",
     "training split only, label column dropped, 64 pixels, per-feature z-score")

# ---- Image segmentation (UCI) ----------------------------------------------
def read_seg(path):
    """Class label is the first field; the 19 numeric features follow it."""
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith(";"):
                continue
            parts = line.split(",")
            try:
                vals = [float(v) for v in parts[1:]]
            except ValueError:
                continue  # header row naming the 19 attributes
            if len(vals) == 19:
                out.append(vals)
    return np.array(out)
X = np.vstack([read_seg(os.path.join(RAW, "segmentation.data")),
               read_seg(os.path.join(RAW, "segmentation.test"))])
save("segmentation", standardise(X), 7,
     "https://archive.ics.uci.edu/ml/machine-learning-databases/image/segmentation.data + segmentation.test (UCI Image Segmentation, sha256 " + sha256(os.path.join(RAW, "segmentation.data")) + ")",
     "train and test files concatenated (230+2100), class column dropped, 19 features, per-feature z-score")

# ---- MNIST ------------------------------------------------------------------
def idx_images(path):
    with gzip.open(path, "rb") as f:
        magic, n, r, c = struct.unpack(">IIII", f.read(16))
        assert magic == 2051, magic
        return np.frombuffer(f.read(), dtype=np.uint8).reshape(n, r * c)

def idx_labels(path):
    with gzip.open(path, "rb") as f:
        magic, n = struct.unpack(">II", f.read(8))
        assert magic == 2049, magic
        return np.frombuffer(f.read(), dtype=np.uint8)

Xi = idx_images(os.path.join(RAW, "mnist-train-images.gz"))
yi = idx_labels(os.path.join(RAW, "mnist-train-labels.gz"))
rng = np.random.default_rng(2026)
sel = []
for c in range(10):
    idx = np.flatnonzero(yi == c)
    sel.append(rng.choice(idx, size=1000, replace=False))
sel = np.sort(np.concatenate(sel))
save("mnist", standardise(Xi[sel].astype(np.float64) / 255.0), 10,
     "https://storage.googleapis.com/cvdf-datasets/mnist/ (MNIST training images + labels, sha256 " + sha256(os.path.join(RAW, "mnist-train-images.gz")) + ")",
     "1000 images per digit sampled without replacement (numpy default_rng(2026), stratified), pixels /255, per-pixel z-score",
     "subset of 10000 points, k=10")

with open(os.path.join(OUT, "manifest.json"), "w") as f:
    json.dump({"generated_by": "scripts/build_instances.py", "instances": MAN}, f, indent=2)
print("\nwrote", os.path.join(OUT, "manifest.json"))
