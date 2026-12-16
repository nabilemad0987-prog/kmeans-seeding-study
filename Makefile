# One command reproduces every table and figure:   make all
# Fast path (compiles, tests, one Iris comparison): make quick
CXX      ?= g++
CXXFLAGS ?= -O3 -std=c++17 -march=native -Wall -Wextra
PYTHON   ?= python3

all: bin_kmeans data tests main scaling ablation baseline tuning analyze

bin_kmeans: src/kmeans.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

data: bin_kmeans
	$(PYTHON) scripts/build_instances.py

tests: bin_kmeans data
	$(PYTHON) tests/test_correctness.py

main: bin_kmeans data
	$(PYTHON) scripts/run_all.py main

scaling: bin_kmeans data
	$(PYTHON) scripts/run_all.py scaling

ablation: bin_kmeans data
	$(PYTHON) scripts/run_all.py ablation

baseline: bin_kmeans data
	$(PYTHON) scripts/sklearn_baseline.py
	$(PYTHON) scripts/analyze_baseline.py

tuning: bin_kmeans data
	$(PYTHON) scripts/tuning.py runs
	$(PYTHON) scripts/tuning.py analyze

analyze:
	$(PYTHON) scripts/analyze.py

quick: bin_kmeans
	$(PYTHON) tests/test_correctness.py
	$(PYTHON) scripts/run_all.py smoke

clean:
	rm -f bin_kmeans
	rm -rf results/tables results/figures results/*.csv

.PHONY: all quick tests main scaling ablation baseline tuning analyze clean
