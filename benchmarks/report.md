# VibeFCA: benchmarking exact concept lattices

[Three-page illustrated PDF](benchmarks.pdf) · [Python quickstart](../README.md#get-started) · [Lean correctness proof](../lean/README.md)

VibeFCA built the complete concept lattice faster than the best matched control on **461 of 461 inputs**, comparing median times. The median speedup was **2.064×**. The smallest was **1.363×**, on a sparse matrix with just 75 concepts. Enumerating the concepts without their links was a closer contest: the smallest advantage was **1.037×**.

These are **single-threaded C++ measurements on a tuned suite**, not timings of a Python interface. The confirmation used fresh timing rounds, not unseen inputs. The results describe this implementation, machine and mix of cases; they do not establish universal dominance or a better asymptotic bound.

## What counts as a win?

A context is a binary matrix of objects (rows) and attributes (columns). A **closed intent** is a set of attributes obtained by intersecting rows. It identifies a concept: the matching objects, its **extent**, can be recovered from the matrix. The two workloads return different things:

- **Intents only:** Frontier (`frontier`) materializes every distinct closed intent, with no support cutoff. Its three local controls are NextClosure (`next`), FCbO (`fcbo`) and an In-Close-style search (`inclose`).
- **Full lattice:** VibeFCA (`sieve`) returns those intents **and** every immediate inclusion link, or cover. Each of the three control enumerators is paired with both Lindig and direct Bordat-style construction. All six pipelines pay for enumeration, indexing and covers; none starts with a precomputed list.

For each input and workload, take each method’s **median of 11 trials**, then divide the **smallest control median by the candidate median**. Above 1× favors the candidate. This is not the median of trial-by-trial ratios. Each input gets one vote, regardless of runtime. Ratios below use unrounded times.

| Workload | Median wins | Median | Geometric mean | Minimum | Maximum |
|:--|--:|--:|--:|:--|:--|
| Full lattice | 461/461 | 2.064× | 2.123× | 1.363× (`r1-05`) | 4.466× (`a5`) |
| Intents only | 461/461 | 1.829× | 2.071× | 1.037× (`r5-05`) | 11.620× (`r9-10`) |

[Fixed protocol](protocol.md) · [Per-input medians and winning controls](results/confirm.csv) · [Group summaries and minima](results/robustness.csv) · [Algorithm and output contract](../docs/algorithm.md)

## 1 · Density changes the comparison

The sweep accounts for **450 of the 461 inputs**. At each probability *p* from 0.1 to 0.9, 50 independently seeded 50 × 20 matrices were generated with Bernoulli cells. The plotted density is the generation probability, not the observed fraction of present cells. The median across the sweep alone was **2.064×** for lattices and **1.829×** for intents.

![At each of nine densities, paired ranges show full-lattice and enumeration speedups over 50 inputs. At p = 0.9 the medians diverge to 2.44× and 8.07×. At p = 0.1 the lattice range stretches from 1.36× to 3.50×.](figures/density.svg)

*Figure 1.* Each thin line spans all 50 per-input ratios; the thick segment runs from the 25th to the 75th percentile (linear interpolation, endpoints included). Circles mark medians. These are differences **between matrices**, not confidence intervals. [Density summaries](results/robustness.csv) · [All individual cases](results/confirm.csv)

**The wide range at 10% splits into two groups.** The 35 matrices with at most 64 concepts had a median lattice speedup of **3.186×**; the other 15 had a median of **1.519×**. At that cutoff the [order builder](../cpp/frontier.hpp) switches between a single-word representation of each adjacency row and the general cover sieve. The split is consistent with that switch, but the groups also differ in output size. This is not an isolated measurement of the optimization.

**The jump at 90% is mostly in enumeration.** The median for intents rises from 1.296× at *p* = 0.8 to 8.066× at 0.9. On these 50 × 20 inputs the [dispatcher](../cpp/frontier.hpp) selects the [dense enumeration path](../cpp/holes.hpp) when at least 80% of cells are present and at least six different attributes each occur as the sole missing entry in some row. Only [r8-33](data/r8-33.cxt) qualifies at *p* = 0.8 (6.382×); all 50 qualify at 0.9. The full-lattice median at 0.9 is only **2.444×**: finding the intents still leaves the cover construction to do.

## 2 · Named contexts: time and output size

The **11 named cases** have a median full-lattice speedup of **2.067×** (intents alone: **1.649×**). They span more than six orders of magnitude in time. A5 has the largest proportional gain, but saves only about 2.5 µs per call. On Mushroom the median falls from **853.44 ms to 298.46 ms** for 238,710 concepts and 1,370,991 covers.

![Logarithmic time comparison on all 11 named inputs. VibeFCA is faster on every row, with speedups from 1.606× on Miss Marple to 4.466× on A5. Mushroom has the largest time difference, about 555 ms.](figures/named.svg)

*Figure 2.* Each line connects two medians for the **same full output**. Each step on the horizontal axis multiplies elapsed time by ten. The control is selected afresh for each row; across the entire 461-input suite all six controls appear as the fastest at least once.

The table gives **microseconds per call** for both methods, rounded to the nearest nanosecond for display. K is the number of intents and L the number of covers. Input identifiers match the [matrix manifest](data/manifest.csv) and [timing table](results/confirm.csv).

| Input | Rows × cols | K | L | Fastest control | Control (µs) | Sieve (µs) | Speedup |
|:--|--:|--:|--:|:--|--:|--:|--:|
| `missmarple` | 12 × 6 | 13 | 21 | `inclose_lindig` | 0.238 | 0.148 | 1.606× |
| `living` | 8 × 9 | 19 | 32 | `inclose_lindig` | 0.414 | 0.233 | 1.778× |
| `animals` | 35 × 11 | 35 | 66 | `inclose_lindig` | 0.948 | 0.469 | 2.023× |
| `a5` | 31 × 32 | 59 | 168 | `fcbo_lindig` | 3.251 | 0.728 | 4.466× |
| `seasoning` | 56 × 37 | 532 | 1,593 | `fcbo_bordat` | 37.443 | 21.055 | 1.778× |
| `zoo` | 101 × 43 | 4,579 | 19,076 | `fcbo_bordat` | 2,347.958 | 743.667 | 3.157× |
| `bob-ross` | 403 × 67 | 3,463 | 12,935 | `fcbo_lindig` | 2,712.083 | 960.584 | 2.823× |
| `segments` | 143 × 56 | 11,878 | 54,959 | `fcbo_bordat` | 6,322.292 | 3,225.000 | 1.960× |
| `random50` | 50 × 50 | 61,105 | 316,488 | `fcbo_lindig` | 23,234.541 | 9,866.250 | 2.355× |
| `nursery` | 12,960 × 32 | 183,079 | 1,133,755 | `fcbo_lindig` | 126,503.417 | 61,209.250 | 2.067× |
| `mushroom` | 8,124 × 119 | 238,710 | 1,370,991 | `fcbo_bordat` | 853,443.666 | 298,459.417 | 2.859× |

The five overview cases in the [protocol](protocol.md) — Miss Marple, Animals, Seasoning Planner, Bob Ross and Zoo — match the expected concept counts and have a **2.023×** median lattice speedup. The named group is not all observational data: `random50` is a separate fair-coin draw (seed 42), not part of the 50 × 20 sweep. Zoo omits animal names but retains the class; Nursery retains all nine fields. Both use one-hot encoding. [Sources, seeds and normalization](scripts/prepare.py)

## 3 · What the extra work produces

![Complete Miss Marple Hasse diagram: 13 closed intents and 21 downward covers. The highlighted chain goes from the empty intent through {2}, {2, 5} and {1, 2, 5} to all six attributes, with 12, 3, 2, 1 and 0 matching objects.](figures/missmarple.svg)

*Figure 3.* The [12 × 6 Miss Marple matrix](data/missmarple.cxt) has 22 present cells. Each node shows the **zero-based column indices** in its intent and the number of rows containing all of them. Read from smaller to larger intents, so extents shrink. A crossing without a node is not a junction. The layout is hand-positioned; all nodes and links come from the [C++ dump](measure.cpp).

For example, both `{2}` and `{5}` connect directly to `{2, 5}`. There is **no** direct link from `{2}` to `{1, 2, 5}` because `{2, 5}` lies between them. Returning 13 sets does not by itself produce these 21 links. This is why enumeration and lattice construction have separate controls.

## How narrow were the wins?

A median win does not mean winning every round. VibeFCA beat all six controls in **11/11 rounds on 459 inputs** and 10/11 on the other two. Frontier alone won every round on **439 inputs**; its lowest count was 7/11. On `r5-05` the fastest enumeration control took 72.724 µs versus 70.115 µs for Frontier. On `r1-05`, the weakest lattice case, the corresponding times were 2.612 µs versus 1.916 µs.

The [sensitivity check](scripts/robustness.py) sorts each method’s 11 samples. Its **middle ratio** is the smallest third-fastest control time divided by the ninth-fastest candidate time. Above 1, the candidate’s middle seven times lie strictly below every control’s middle seven. All **461** lattice cases passed (minimum 1.270); **457** enumeration cases passed (minimum 0.941). The four exceptions were all at *p* = 0.5.

| Enumeration input | Original speedup | Rounds won | Middle ratio | Recheck pooled | Five process speedups, min–max |
|:--|--:|--:|--:|--:|--:|
| `r5-05` | 1.037× | 8/11 | 0.941 | 1.181× | 1.002–1.361× |
| `r5-15` | 1.297× | 7/11 | 0.957 | 1.268× | 1.241–1.381× |
| `r5-20` | 1.326× | 10/11 | 0.991 | 1.331× | 1.265–1.437× |
| `r5-28` | 1.141× | 8/11 | 0.951 | 1.148× | 1.114–1.196× |

The [separate recheck](results/recheck.csv) used five fresh processes, rotating file order but keeping each file’s method-order seed. The pooled column recomputes the ratio from **55 new samples per method** (5 × 11), not from five speedups or a blend with the original run. One process was essentially tied at **1.002×**. Neither these ranges nor the middle-ratio check are significance tests. [Original samples](results/confirm-raw.csv) · [Recheck procedure](scripts/recheck.py)

## Upstream programs · separate comparison

The [supplementary table](results/upstream-ms.csv) covers only **20 inputs**: the 11 named cases and the first draw at each density (`r1-00` through `r9-00`), not density averages. These runs used different output contracts and overlapped other exploratory work. Matching counts are a sanity check, not the primary benchmark’s exact equality check. **None of these programs enters the speedup denominator.**

For example, the native lattice builders trade places between Zoo and Mushroom. FCA4J builds a Hasse diagram with **reduced labels**, not the complete intent vectors timed here. The local column repeats the original confirmation medians for scale; it is not a new head-to-head run.

| Input | VibeFCA (ms) | FCA4J AddExtent (ms) | FCA4J LatticeCbO CSR (ms) |
|:--|--:|--:|--:|
| `zoo` | 0.744 | 12.159 | 3.507 |
| `mushroom` | 298.459 | 1,897.510 | 3,052.168 |

- [Native adapters](scripts/upstream/native.md) used seven measured batches after warmup. AddExtent had the lower median of the two FCA4J builders on 7 inputs and CSR on 13. In-Close5 counted concepts only. [Native observations](results/native.csv)
- [Other enumeration adapters](scripts/upstream/rust-python.md) used one warmup and five measured calls. ODIS streams extent–intent pairs to a count; Caspailleur LCM materializes intents. The [ODIS NextClosure](results/odis.csv) and [Caspailleur](results/casp.csv) attempts on Mushroom exceeded a **35 s whole-attempt** budget. The [150 s retries](results/retry.csv) completed. The summary uses their medians; a timeout is neither a per-call measurement nor a win.

## Measurement record and regeneration

**Host and timer.** Apple M3 Pro (ARM64), 36 GiB, macOS 27.3.1, Apple Clang 21.0.0, `-std=c++20 -O3 -march=native`. The main run used one process and one compute thread, without processor affinity or a frequency lock. Inputs and methods shared a host and thermal state. The [evidence guide](results/README.md) separates the exploratory pilots used for tuning from confirmation; no pilot is pooled here.

**Timing boundary.** The [driver](measure.cpp) parsed each input and packed a common context outside the timer. Before measurement it canonicalized intents, renumbered covers, rejected duplicates and compared the exact outputs. Timed calls include method-specific preparation, materialization and teardown. After warmup, batch size doubled to at least 250 µs or 65,536 calls and stayed fixed per method and input. Method order was reshuffled each round. Each of the **55,781 observations** (461 inputs × 11 methods × 11 trials) is steady-clock **nanoseconds per call**, already divided by batch size, not time per concept.

**Rebuild the figures, not the experiment.** Run from the repository root. This builds the driver, checks the frozen evidence, and regenerates and tests the SVGs.

```sh
make verify figures benchmark-test
```

To regenerate the [printable brief](benchmarks.pdf) for the frozen run, install `rsvg-convert` (librsvg) and run `make report` after the figure step. Its [typesetting script](scripts/print_report.py) embeds the same three vector charts with commentary specific to this run.

The [illustrator](scripts/illustrate.py) uses only the standard library. It reads the frozen medians and runs only `benchmarks/build/fca dump benchmarks/data/missmarple.cxt` for the graph. The [checks](test_figures.py) compare the figures with the raw samples and independently reconstruct the Miss Marple intents and covers from the matrix. No timing or summary-writing command is needed. [Build inputs](results/build-inputs.sha256) · [Evidence checksums](results/evidence.sha256)
