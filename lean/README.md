# VibeFCA: what Lean proves about Frontier–Sieve

## Result

For **every** natural number `m` and **every** list of incidence rows over `Fin m`, the theorem [`Frontier.finite_correct`](Frontier/Concepts.lean) gives four guarantees. There is no assumption about density, nonempty dimensions, uniqueness of object descriptions, or expected counts.

1. The node list contains no duplicate intent.
2. The directed edge list contains no duplicate pair.
3. An object set `E` and attribute set `B` are mutual derivations **iff** `B` is a returned node and its reconstructed extent equals `E`.
4. An edge `(A,B)` is returned **iff** A and B are both concept intents, the extent of A strictly contains the extent of B, and there is no formal concept strictly between them.

Objects are `Fin rows.length`, not the set of distinct row descriptions. Two equal rows have distinct object positions. The abstract specification uses the same edge direction as the [C++](../cpp/frontier.hpp) and [Python](../src/vibefca/__init__.py) interfaces: inclusion increases on intents and decreases on extents.

## Reproduce the proof

Install [elan](https://lean-lang.org/install/). The [toolchain pin](lean-toolchain) selects Lean 4.37.1, with `Std` only; no Mathlib download is involved. From the repository root:

```sh
cd lean
lake build
lake env lean -DwarningAsError=true Audit.lean
# Optional: replay the proofs in the compiled modules with Lean's checker.
lake env leanchecker Frontier.Core Frontier.Search Frontier.Sieve Frontier.Order Frontier.Concepts Frontier.Optimizations Frontier.Terminals Frontier.Holes Frontier.Pooled
```

The [audit](Audit.lean) prints the theorem types and the transitive axioms used. The main theorem depends only on the usual Lean foundations `propext`, `Classical.choice`, and `Quot.sound`. There are no project axioms or admitted goals. `#print axioms` reports assumptions, not the number of test cases. See [Lean's explanation of axioms and computation](https://lean-lang.org/theorem_proving_in_lean4/axioms_and_computation.html) and the [Lake reference](https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Lake/).

## Proof map

| Module | Key statement and argument |
|---|---|
| [Core](Frontier/Core.lean) | `Close rs B` is the intersection of all rows containing B. `extensive`, `mono`, `close_closed`, and `least` establish the closure laws. `Cover` is defined independently of any search by excluding intermediate closed intents. |
| [Search](Frontier/Search.lean) | `region_split` partitions a closed extension into a branch adding the current pivot and a branch leaving it out. `mem_visit` proves coverage by induction over the unprocessed suffix. `visit_nodup` proves disjointness: the include branch forces the pivot; the exclude branch cannot acquire it later. `frontier_correct` combines these results for any order containing every attribute exactly once. |
| [Sieve](Frontier/Sieve.lean) | `unit_cover` settles one-attribute deletions. `fixed_if_not_unit` proves all other neighbors retain those attributes. `separating_row` shows any proper closed subset lies under a proper row projection. Therefore an intermediate concept would produce a strictly larger retained projection, contradicting maximality. `sieve_correct` proves both directions. |
| [Order](Frontier/Order.lean) | `sievePred_correct` turns the mathematical criterion into a list algorithm with membership probes, row filtering, projection, maximality and deduplication. `preds_correct` also covers the ≤64-node direct order test. `connect_nodup` uses distinct targets and distinct predecessors per target. `assemble_correct` accepts **any** duplicate-free exact node enumeration. `lattice_correct` instantiates it with the canonical frontier. |
| [Concepts](Frontier/Concepts.lean) | `double_derivation` connects intent closure to original object positions. `reverse_proper` and `cover_concept_edge` transfer strict inclusion and immediate neighbors to extent order. `finite_correct` discharges the attribute-order hypotheses using `List.finRange`. |
| [Holes](Frontier/Holes.lean) | `union_iff_closed` proves the complement characterization. `lane_iff_covered` inducts over the enabled skip/union update. `step_idem` permits applying the same generator again. `decode_iff` gives exactly one residual/lane key for each closed intent. No independence assumption is made for nonfree bits. |
| [Terminals](Frontier/Terminals.lean) | `triple_iff_closed` and `triple_iff_extent` establish the terminal projection identities including proper pair tests, direct singleton flags and singleton recovery via pairs. Filtering respects repeated rows. |
| [Pooled](Frontier/Pooled.lean) | `Pooled.output_iff` lifts terminal emission to recursive set-valued search. Soundness and coverage are separate because a pooled pair may be reached from more than one branch. `paths_agree` identifies the sets of intents from canonical, pooled and dense search. |
| [Optimizations](Frontier/Optimizations.lean) | `inherited_rejection` proves the condition for reusing an earlier witness. `live_suffix` justifies discarding absent columns when there is support; `empty_extent_intent` handles the exception. `grouped_meet`, `rank_attributes`, `repack_rows` and `thin_residual` justify grouping, attribute reindexing, duplicate-row compression, and the two-remaining-bit shortcut. |

### What the dense branch assumes

`Holes.Free rs P` means every coordinate chosen for P has a **real singleton hole** in the input. `Holes.Schedule rs P gs` requires all scheduled generators to come from row holes, and every row hole not contained in P to occur, including deferred singletons. These assumptions allow reordering, duplicate generators and skipping pure-P holes. The theorem works for arbitrary P, including the six-bit choice represented by a 64-bit word in the native code. A lane only enables a generator when it contains every free bit that generator requires. Without this condition one could emit invalid unions.

## Verification boundary

This is a proof of a **mathematical algorithm**, not a finite enumeration test and not a compiler-level refinement proof. The list model uses predicates, classical decisions and structural recursion; the optimized path lemmas reason about row sets, keys and transitions. It does not call C++ or read the benchmark answers. `lattice_correct` proves duplicate-free **lists** for the canonical search and order builder; the alternate searches are related at the level of **set membership** and key identities. It does not prove the behavior of native memory writes or scheduling, the concrete dispatch thresholds, packed shifts, overflow handling, hash table, CPython reference counts, or input parser. Neither does it imply a runtime advantage.

The separate [native oracle](../tests/test_native.cpp) and [binding tests](../tests/test_vibefca.py) exercise implementation behavior. The [benchmark evidence](../benchmarks/results/README.md) records performance, which is a different question from correctness.
