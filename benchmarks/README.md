# VibeFCA benchmarks

[Detailed report](report.md) · [Illustrated brief](benchmarks.pdf) · [Protocol](protocol.md) · [Context sources](references.md) · [Evidence guide](results/README.md)

All primary results are for the single-threaded C++ solver, not Python ingestion or conversion. `frontier` and `sieve` in the CSV files are historical identifiers for the enumeration-only and complete-lattice workloads. `data/` contains 461 normalized CXT inputs, `results/` holds the frozen measurements, and `scripts/upstream/` holds adapters for supplementary implementation comparisons.

## Check the recorded experiment

From the repository root, with a C++20 compiler and uv:

```sh
make native verify benchmark-test
benchmarks/build/fca dump benchmarks/data/missmarple.cxt
```

`dump` emits `intent NODE ATTR...` and `edge SOURCE TARGET` records. IDs are zero-based. For each edge the source intent is an immediate proper subset of the target intent. The node numbering depends on traversal order.

Recompute the tables **without timing anything**:

```sh
cd benchmarks
uv run --no-project python scripts/run.py summarize
uv run --no-project python scripts/robustness.py
uv run --no-project python scripts/compare.py
cmp results/confirm.csv local/summarize.csv
cmp results/robustness.csv local/robustness.csv
cmp results/upstream-ms.csv local/upstream-ms.csv
```

The optional [inspection notebook](results/inspect.ipynb) uses just the Python standard library. For a clean data acquisition run, execute the [preparation script](scripts/prepare.py) in an empty working directory and compare its generated manifest with the [recorded one](data/manifest.csv); the script writes `data/` relative to its working directory.

## Run new measurements

From the repository root, `make benchmark` runs all 11 methods across the full suite, including warmup and exact output checks. Allow several minutes; avoid concurrent timing jobs. It writes `benchmarks/local/confirm-raw.csv` and `benchmarks/local/confirm.csv` (overwriting only earlier local runs). `make verify` checks original inputs and recorded evidence, not new timings. For a small test:

```sh
make native
cd benchmarks
./build/fca tune data/animals.cxt
```

From `benchmarks/`, `uv run --no-project python scripts/recheck.py` repeats the four narrow comparisons from the original run in five fresh processes, saving `local/recheck.csv`. For additional implementations see [native C/C++](scripts/upstream/native.md) and [Rust/Python](scripts/upstream/rust-python.md). Their output contracts are different; no cross-language result is part of the primary speedup.

## Reproduce the illustrations

From the repository root, `make figures` draws the SVGs from the saved measurements and a single untimed Miss Marple lattice dump. `make report` also typesets the three-page PDF using `rsvg-convert` from librsvg. No performance measurements are launched by either target.
