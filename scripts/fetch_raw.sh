#!/bin/sh
# Downloads the public datasets into data/raw/. Idempotent.
set -e
cd "$(dirname "$0")/.."
mkdir -p data/raw
U=https://archive.ics.uci.edu/ml/machine-learning-databases
curl -sSL -o data/raw/iris.data          "$U/iris/iris.data"
curl -sSL -o data/raw/wine.data          "$U/wine/wine.data"
curl -sSL -o data/raw/optdigits.tra      "$U/optdigits/optdigits.tra"
curl -sSL -o data/raw/segmentation.data  "$U/image/segmentation.data"
curl -sSL -o data/raw/segmentation.test  "$U/image/segmentation.test"
curl -sSL -o data/raw/mnist-train-images.gz https://storage.googleapis.com/cvdf-datasets/mnist/train-images-idx3-ubyte.gz
curl -sSL -o data/raw/mnist-train-labels.gz https://storage.googleapis.com/cvdf-datasets/mnist/train-labels-idx1-ubyte.gz
echo "raw data in data/raw/"
