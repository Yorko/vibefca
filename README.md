# VibeFCA

## Intro

`VibeFCA` algorithm is a novel concept enumerating and lattice building algorithm, On 461 contexts, we compare VibeFCA against three enumeration baselines (NextClosure, Fast Close-by-One, and In-Close) and six complete lattice pipelines formed by pairing each enumerator with Lindig and Bordat cover construction, measuring each context against the fastest baseline for that input. The median per-input speedup over the fastest baseline is **1.829×** for enumeration and **2.064×** for full construction. On the densest random series these gains diverge: **8.066×** and **2.444×**, respectively.

See the [technical paper](https://arxiv.org/submit/8605685/view) (placeholder) for methods and experiments. The [Lean proofs](https://github.com/Yorko/vibefca/blob/main/lean/README.md) cover the mathematical algorithm, not the compiled binaries.

## Get started

Install from PyPI (requires CPython 3.10+; installing from source also needs a recent Clang or GCC supporting C++20 and 128-bit integers):

```sh
pip install VibeFCA
```

Quick example:

```python
import vibefca

# Three objects, three attributes. Each object lacks a different attribute.
g = vibefca.lattice(['110', '101', '011'])
print(len(g), len(g.edges))                  # 8 concepts, 12 covers
node = g.intents.index((0,))
print(g.extent(node))                        # (0, 1): objects with attribute 0

# Load a .cxt file (from the repository)
marple = vibefca.lattice_from_cxt('benchmarks/data/missmarple.cxt')
print(len(marple), len(marple.edges))         # 13 concepts, 21 covers
```

Or run from a local clone using [uv](https://docs.astral.sh/uv/) (no separate C++ build or Lean installation is needed):

```sh
uv sync --frozen
uv run --no-sync python -c "import vibefca; g = vibefca.lattice(['110', '101', '011']); print(len(g), len(g.edges))"
```

- `lattice(rows)` accepts equal-width binary strings or rows of booleans or 0/1 integers. For zero rows, use `lattice([], n_attributes=3)` to specify the width.
- `g.intent(i)` returns attribute positions; `g.extent(i)` returns matching original row positions, including duplicates. Each pair in `g.edges` points from a smaller intent to a larger one with no intermediate concept. IDs are zero-based and traversal-dependent.
- `enumerate_masks(rows)` skips edge construction. Bit `j` of each integer indicates attribute `j`. A complete lattice exposes the same representation as `g.intent_masks`.

The current native implementation supports at most **128 attributes** and **1,000,000 objects**. The number of concepts can grow exponentially. See the [Python API](https://github.com/Yorko/vibefca/blob/main/src/vibefca/__init__.py) for details.

## Benchmarks

VibeFCA built the complete lattice in less time on **461 of 461 contexts** in the recorded experiment. The median speedup was **2.06×**, with a range of **1.36× to 4.47×**.

![Full lattice speedup on all 461 contexts ranked from smallest to largest. The minimum was 1.36 times, the median 2.06 times and the maximum 4.47 times the fastest matched control.](https://raw.githubusercontent.com/Yorko/vibefca/main/benchmarks/figures/speedup.svg)

Each point compares VibeFCA with the **fastest of six C++ control pipelines for that input**, using median times over 11 interleaved rounds on one Apple M3 Pro thread. Timings include enumeration and cover construction, but exclude parsing and Python conversion. The suite contains 11 named cases and 450 generated matrices. It was used for tuning, so these are not predictions for unseen data.

### Running times against other implementations

Each dot shows the median runtime on one of the [20 shared contexts](https://github.com/Yorko/vibefca/blob/main/benchmarks/results/upstream-ms.csv). Diamonds show the geometric mean across all 20, giving each context equal weight.

![Runtime comparison across 20 contexts. Geometric mean times for lattice construction: VibeFCA 0.149 ms, FCA4J 2.711–5.074 ms. For enumeration: VibeFCA 0.027 ms, In-Close5 0.511 ms, ODIS 2.202–3.902 ms, Caspailleur 76.601 ms.](https://raw.githubusercontent.com/Yorko/vibefca/main/benchmarks/figures/upstream.svg)

These are **separate measurements**, not the six matched controls above. VibeFCA stores intents; [FCA4J](https://github.com/Yorko/vibefca/blob/main/benchmarks/scripts/upstream/native.md) returns covers with reduced labels, In-Close5 counts concepts, [ODIS](https://github.com/Yorko/vibefca/blob/main/benchmarks/scripts/upstream/rust-python.md) streams extent–intent pairs, and Caspailleur sorts intents. The chart uses native VibeFCA timings, without Python conversion.

[Benchmark report](https://github.com/Yorko/vibefca/blob/main/benchmarks/report.md) · [Raw samples](https://github.com/Yorko/vibefca/blob/main/benchmarks/results/confirm-raw.csv) · [Reproduce the experiment](https://github.com/Yorko/vibefca/blob/main/benchmarks/README.md) · Published paper: *TBD*

## Disclaimers

**Affiliation.** This is not an officially supported Google product or official Google research. It is an independent personal experiment; the views and conclusions expressed here are solely those of the author and do not necessarily reflect those of Google.

**AI usage.** Google AI models (Gemini Carbon and Helium) were used to produce the code, run benchmarks, and write the majority of this report.
