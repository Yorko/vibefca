# Supplementary upstream enumeration runs

These measure different outputs, **not** a Hasse diagram or complete ordered lattice:

- ODIS 2026.12.1: drain `ConceptEnumerator::enumerate_concepts(...).count()` on a parsed `FormalContext<String>`. Both [NextClosure](https://github.com/domduerr/odis/blob/aedbd4ef319cbae2ef27ad1b6ea9f157270ac720/src/algorithms/next_closure.rs#L41-L68) and [FCbO](https://github.com/domduerr/odis/blob/aedbd4ef319cbae2ef27ad1b6ea9f157270ac720/src/algorithms/fcbo.rs#L124-L236) stream indexed extent–intent bitset pairs without retaining all concepts. [Upstream benchmark](https://github.com/domduerr/odis/blob/aedbd4ef319cbae2ef27ad1b6ea9f157270ac720/benches/concept_enumeration.rs) uses the same consumption pattern.
- Caspailleur 0.2.2: time the [whole `list_intents_via_LCM` call](https://github.com/smartFCA/caspailleur/blob/2898fe54064d42f835c05f993e1e4c70a99a5651/caspailleur/mine_equivalence_classes.py#L20-L54) on prebuilt bitarrays, `min_supp=0, n_jobs=1`. It converts transactions, runs scikit-mine 1.0.0 LCM at support ≥1, converts and sorts the materialized intents, and adds missing extrema. It does not return extents. Reading the length and releasing the returned list are outside the timer.

One untimed warmup then five calls on the same context, serially within this driver; no parsing, startup or CSV I/O in elapsed wall time (`Instant` / `perf_counter_ns`). [ODIS](../../results/odis.csv) and [Caspailleur](../../results/casp.csv) report integer ns per call, median, counts checked on each call, and SHA-256 of the exact [input](../../data/manifest.csv). Short single calls are noisy; this was a shared machine, not an isolated CPU, so other activity may have affected timings. `timeout35s` means the **whole** six-call attempt including setup exceeded the budget (subprocess timeout for Rust, POSIX alarm for Python); it is not a bound on a single call. Partial samples are discarded. The nine `r*-00` contexts are individual draws, not density averages. Agreement in counts alone cannot establish equality of the emitted sets.

## Observations

58 of 60 initial attempts finished. All three counts agreed on the 19 shared contexts. On `mushroom`, only ODIS FCbO completed under the 35 s budget; the other two had one [separate retry](../../results/retry.csv) with 150 s per method and the same one-plus-five protocol. Both retries completed and matched the FCbO count. The table uses the retry medians (†) for those two cells. ODIS NextClosure had a lower median than FCbO on 17 of 20 cases. The exceptions were `bob-ross`, `nursery` and `mushroom`. These observations describe particular implementations and inputs, not asymptotic behavior.

| Context | Count | NextClosure (ms) | FCbO (ms) | Caspailleur LCM (ms) |
|---|---:|---:|---:|---:|
| `bob-ross` | 3,463 | 16.58 | 14.51 | 286.18 |
| `random50` | 61,105 | 60.14 | 145.99 | 3,139.62 |
| `nursery` | 183,079 | 1,478.72 | 939.86 | 5,535.28 |
| `mushroom` | 238,710 | 9,654.11† | 2,895.43 | 24,111.23† |

## Reproduce

Measured on Apple M3 Pro, macOS 27.3.1, Homebrew rustc and Cargo 1.87.0, uv 0.9.7, CPython 3.11.11. Start at the project root with contexts prepared and `WORK` set to an empty private build directory. Output goes there, not over the recorded results.

```sh
set -eu
root=$PWD
cd "${WORK:?set WORK to a private build directory}"
git clone https://github.com/domduerr/odis.git
git -C odis checkout --detach aedbd4ef319cbae2ef27ad1b6ea9f157270ac720
mkdir -p odis/src/bin
cp "$root/benchmarks/scripts/upstream/odis_reference.rs" odis/src/bin/
CARGO_RESOLVER_INCOMPATIBLE_RUST_VERSIONS=fallback cargo update --manifest-path odis/Cargo.toml \
  -p icu_collections -p icu_locale_core -p icu_normalizer -p icu_normalizer_data \
  -p icu_properties -p icu_properties_data -p icu_provider
shasum -a 256 odis/Cargo.lock
cargo build --manifest-path odis/Cargo.toml --release --locked --bin odis_reference
uv run --no-project --python 3.11.11 python "$root/benchmarks/scripts/upstream/casp_reference.py" odis > odis.csv

git clone https://github.com/smartFCA/caspailleur.git
git -C caspailleur checkout --detach 2898fe54064d42f835c05f993e1e4c70a99a5651
PYTHONPATH="$PWD/caspailleur" uv run --no-project --python 3.11.11 \
  --with-requirements caspailleur/requirements.txt python -W ignore::FutureWarning \
  "$root/benchmarks/scripts/upstream/casp_reference.py" casp > casp.csv
# Separate retry of just the two original mushroom timeouts:
PYTHONPATH="$PWD/caspailleur" uv run --no-project --python 3.11.11 \
  --with-requirements caspailleur/requirements.txt python -W ignore::FutureWarning \
  "$root/benchmarks/scripts/upstream/casp_reference.py" retry > retry.csv
```

The committed ODIS lock requires Rust ≥1.88 for ICU 2.3.x, a transitive URL dependency. With Rust 1.87, the command above resolved just those seven crates to 2.2.0 (resulting lock SHA-256 `53062cd4ca22025a0a839271dc6f6a899325c6bb52574e3e178f31719a732f18`). Neither upstream algorithm was edited. Python uses the pinned [upstream requirements](https://github.com/smartFCA/caspailleur/blob/2898fe54064d42f835c05f993e1e4c70a99a5651/requirements.txt); the warning filter prevents repeated scikit-learn deprecation notices in the timed loop. For a subset append context names (e.g. `animals zoo`) after `odis` or `casp`.
