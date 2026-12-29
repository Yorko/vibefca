# Native upstream comparison (secondary)

These are **not** the paper's process times or the controlled, common-output comparisons. The adapters call upstream algorithms in their original orientation without a JVM. No algorithm source edits.

[Recorded results](../../results/native.csv) cover the 11 named inputs and the first generated instance at each density (`r1-00` to `r9-00`), **not** density averages. All 60 measurements completed. Concept counts agreed across methods, and both FCA4J methods agreed on cover counts. Of the two lattice methods, AddExtent had a smaller median on 7 contexts, CSR on 13. In-Close5 does less output work than either lattice method; do not include it in this win count.

- [FCA4J native](https://github.com/guti34/fca4j-project/tree/d53f9bf704f9a095be94a9d9b7052a428c8b897b/fca4j-core-natif/src/main/native): `run_addextent_flat` (`addextent`) and `run_latticecbo_csr_flat` (`latticecbo`) build a **Hasse diagram with reduced labels**, not full sets for every concept. The paper's Java AddExtent is a different benchmark.
- [In-Close5](https://github.com/rveroneze/inclose5/tree/731b2b7e0170587c7f353766aba4fc9da639735c): `runInClose(..., 0, 0)` enumerates **concepts only**, including empty sides. Link a count callback instead of the `BicsUtils.cpp` formatter, reset `g_cont` and free the upstream scratch array `g_RW` on every call. No list is retained. Missing edges mean not computed, not zero.

### FCA4J details

Both C APIs return an allocated integer array beginning with `N, E`, then `E` pairs `(child, parent)` (smaller to larger **extent**), then for each concept two length-prefixed lists: reduced object IDs and reduced attribute IDs. A reduced extent drops objects found in the children; a reduced intent assigns each attribute to the concept whose extent equals its column. Union labels over the node and its descendants for a full extent, or over the node and its ancestors for a full intent. Neither reconstruction is charged. The adapter reads the two counts, checks `length = 2 + 2E + 2N + objects + attributes`, then frees the array. See [flat format](https://github.com/guti34/fca4j-project/blob/d53f9bf704f9a095be94a9d9b7052a428c8b897b/fca4j-core-natif/src/main/native/core/conceptorder.c#L249-L317), [AddExtent labels](https://github.com/guti34/fca4j-project/blob/d53f9bf704f9a095be94a9d9b7052a428c8b897b/fca4j-core-natif/src/main/native/algo/addextent.c#L155-L189) and [CSR labels and serialization](https://github.com/guti34/fca4j-project/blob/d53f9bf704f9a095be94a9d9b7052a428c8b897b/fca4j-core-natif/src/main/native/algo/latticecbo.c#L1460-L1642).

The adapter forces `FCA4J_THREADS=1` and `FCA4J_PROFILE=0` before invoking FCA4J. Upstream [detect_nthreads](https://github.com/guti34/fca4j-project/blob/d53f9bf704f9a095be94a9d9b7052a428c8b897b/fca4j-core-natif/src/main/native/algo/latticecbo.c#L386-L400) honors a positive override instead of using the online CPU count. CSR calls it at lines 1351, 1440, 1502 and 1565. This is **one worker**, not a thread-free build. Timings include packing the Roaring columns, creating and joining pthreads, and allocating the reduced-label output. AddExtent and In-Close5 are serial.

### Timing

Each input/method pair has a fresh process, run sequentially. Exclude startup, reading CXT, and building the upstream input (`BinaryContext` or `bool**`); include algorithm calls, output handling above and result teardown. `steady_clock` wall time: run once for counts, then warm up in batches of 1, 2, 4, … calls until ≥1 ms or 65,536 calls. Seven more batches at that size give the per-call milliseconds `ms1`…`ms7` and their median. Every call must repeat the counts. The 60 s cap is for the **whole process**, not a lower bound on a single call. Counts are sanity checks, not equality proofs on the returned sets or edges. Rows contain SHA-256 of the exact input for joining with the manifest. No process affinity or fixed frequency.

## Replication

Prepare the data first. Run from the repository root with a clean private build directory, `uv`, Git, Clang and a POSIX shell. These measurements used Apple M3 Pro / arm64, macOS 27.3.1, Apple Clang 21.0.0. Do not set upstream `FCA4J_SPAWN`, `FCA4J_SPAWNDEPTH` or `FCA4J_MAXTASKS` overrides.

```sh
sh -eu <<'BUILD'
repo=$PWD
work=$(mktemp -d)
cd "$work"
git clone https://github.com/guti34/fca4j-project.git fca4j
git -C fca4j checkout --detach d53f9bf704f9a095be94a9d9b7052a428c8b897b
git clone https://github.com/rveroneze/inclose5.git inclose5
git -C inclose5 checkout --detach 731b2b7e0170587c7f353766aba4fc9da639735c
f=fca4j/fca4j-core-natif/src/main/native
i=inclose5
flags='-O3 -march=native -funroll-loops -DNDEBUG'
clang $flags -std=gnu11 -I"$f" -I"$f/croaring" -c \
  "$f/croaring/roaring.c" "$f/core/context.c" "$f/core/strbuf.c" \
  "$f/core/conceptorder.c" "$f/core/closure.c" "$f/algo/addextent.c" "$f/algo/latticecbo.c"
clang++ $flags -std=c++17 -c "$i/inclose.cpp" "$i/globalsv.cpp"
clang++ $flags -std=c++17 -I"$f" -I"$i" -Wall -Wextra "$repo/benchmarks/scripts/upstream/native.cpp" \
  roaring.o context.o strbuf.o conceptorder.o closure.o addextent.o latticecbo.o inclose.o globalsv.o -pthread -o native
uv run --offline --no-project python "$repo/benchmarks/scripts/upstream/native.py" \
  missmarple animals seasoning bob-ross zoo living a5 segments random50 \
  r1-00 r2-00 r3-00 r4-00 r5-00 r6-00 r7-00 r8-00 r9-00 nursery mushroom > native.csv
printf 'Saved %s/native.csv\n' "$work"
BUILD
```

Omit all context names for the full 461 contexts. Smoke check: the three rows `.XX`, `X.X`, `XX.` give eight concepts and twelve covers (where applicable). Also tested repeated rows, full and empty relations, a 65-row and a 66-column context, and rejection of invalid incidence characters.
