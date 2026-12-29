# Dyadic FCA experiment — fixed protocol

The question is whether one exact generator, without dataset IDs or an oracle selector, improves on every input. This is an empirical search, not a proof of universal dominance. No support cutoffs. Compare (1) all distinct closed intents, and (2) all distinct closed intents plus the directed transitive reduction. Intents are lossless concept IDs: their extents are recoverable by derivation. Do not credit enumeration as building the order. No claim of a speedup over all published code.

## Inputs, fixed before measuring

- Ben Sassi & Bazin Table 2: Miss Marple, Animals, Seasoning Planner, Bob Ross, Zoo (one-hot, class included, omit animal name). Expect 13, 35, 532, 3463, 4579. Flag any mismatch.
- Their §4.2 design: 50 independent 50×20 Bernoulli contexts per density 0.1, …, 0.9; report per-instance results too. Seeds are new.
- GitHub: ODIS living beings + A5, a fresh 50×50 fair-coin case as in its benchmark, Concepts segments and Mushroom. UCI Nursery (all nine fields). Keep encoding differences visible.

## Comparisons

Use one CPU thread, fixed inputs, common packed representation and compiler for the primary comparisons. Include optimized vertical In-Close-style, lectic and failure-caching CbO references for enumeration; compare covers with a direct maximal-intersection construction. Also measure actual upstream packages separately where runnable. Record variants, output semantics, truncations or failures. Use medians of interleaved repeated batches, excluding file parsing, charging algorithm-specific preparation and the same output contract. Record raw samples. Require correct outputs and a speedup >1 against the fastest comparable baseline per input, and check variability on narrow wins. Do not remove hard inputs, or count timeouts as wins. Separate tuning from a fresh confirmation run.

The [report](report.md) documents the outcomes, including the separate recheck of four close enumeration cases. The original run files are in [results](results/README.md).
