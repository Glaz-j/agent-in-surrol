# Paired interface figures

These figures summarize the completed 200-episode Astra comparison only. They do
not include the pilot, stopped repair v2, or ongoing repair v3 results.

- Main figure: [SVG](paired_outcomes_tokens.svg), [300 dpi PNG](paired_outcomes_tokens.png).
- Token-component supplement: [SVG](paired_token_components.svg), [300 dpi PNG](paired_token_components.png).
- [Exact numbers and all 100 paired observations](figure_numbers.json).
- [Reproduction script](make_figure.py).

## Suggested main caption

**Paired SurRoL interface comparison on development-exposed scenarios.**
(A) Backend outcomes for cells and direct primitive tools under expert-knowledge
prompts and the same primitive library, with ten seeds per task. Goal-task success
is 89/90 for both interfaces. ActiveTrack is reported separately as survival for
500 steps (10/10 for both), not as goal success or tracking quality.
(B) Total provider-reported tokens per episode for 100 task-seed pairs; the axes
use the same logarithmic scale, and the dashed line denotes equal token counts.
Task symbols correspond to panel A. All pairs, including the shared BiPegTransfer
seed-4 failure, are retained. No jitter is applied; overlapping marks can obscure
individual points. Aggregate totals are 4,550,805 tokens for cells and 8,525,375 for
primitive tools (ratio 0.534). Input includes cached input; reasoning tokens are
already part of output and are not added again. Every scenario and the expert
knowledge had prior development exposure, and each pair ran cells before tools.
This is a descriptive interface control, not a held-out generalization, billing,
or algorithmic-novelty result. The returned model field is `gpt-6-astra`, with
`reasoning_effort=high`; this identifies the reported route, not independently
verified provider engine internals.

## Suggested supplement caption

**Paired input, output, and total token distributions.** Each panel contains the
same 100 task-seed pairs on equal logarithmic x/y scales. Aggregate cells/tools
ratios are 0.532 for input, 1.103 for output, and 0.534 for total tokens. The cells
interface therefore has a smaller aggregate input/total count but a larger output
count. Input includes cache; output includes reasoning. The main figure's exposure,
shared-primitive, ordering, survival, and interpretation limits apply unchanged.

## Numeric cross-check

| Tokens per episode | cells median [Q1, Q3] | tools median [Q1, Q3] | Pairs with cells lower / equal / higher |
|---|---:|---:|---:|
| Input | 40,073.5 [21,543, 49,814.75] | 68,555.5 [32,987.75, 106,308] | 92 / 0 / 8 |
| Output | 269 [138.5, 385.75] | 234 [119, 366] | 11 / 1 / 88 |
| Total | 40,324 [21,647, 50,204] | 68,790.5 [33,074.5, 106,650.75] | 91 / 0 / 9 |

Quantiles use linear interpolation at sorted index `(n - 1) * p`. Aggregate ratios
are ratios of sums, not means or medians of the per-pair ratios. All 100 outcome
pairs agree: 99 satisfy their task's predicate and one fails both interfaces;
ActiveTrack's ten survival pairs remain separate in the outcome table.

## Reproduce and provenance

Run from the repository root, using an existing Python with matplotlib:

```bash
python results/astra-paired-200-20261107/figures/make_figure.py
```

The default reads the published `runs/astra-paired-200-20261107` directory. To read
the immutable archive extraction used for this rendering:

```bash
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  results/astra-paired-200-20261107/figures/make_figure.py \
  --suite _internal/archive-2bc8a39-paired200/runs/astra-paired-200-20261107
```

`--out` redirects all generated files; `--report` can locate the audit report when
using another checkout. No simulator, executor, HTTP client, or model is imported.
No dependency installation is required. The render used existing WSL matplotlib
3.11.2. The first Windows rendering attempt failed because its existing NumPy and
matplotlib binaries were incompatible; no Windows or WSL dependencies were changed.

The source audit binds manifest
`d7e5a3c83ebff3842a8b278543a43eb387c6b7b0aa08281df115c337cb410546`
and archived raw commit `2bc8a396f9101648262564b49eada8b8b7a22453`.
The plotting script requires the complete 200-episode/100-pair audit, verifies the
manifest digest, and rehashes 600 archived `result.json`, `runtime/accounting.json`,
and `runtime/responses.jsonl` files against that report. It independently sums the
recorded reply usage, verifies the backend verdicts and paired fingerprints,
checks input/cache and output/reasoning subset arithmetic, and checks per-task and
aggregate counts. Missing or inconsistent evidence raises an error. It does not
repeat the full independent protocol audit or validate provider billing.

The numbers JSON records the report, script, archive-verification, and selected
raw-file hash-manifest digests; it contains each pair's exact counters, descriptive
distributions, and task numerators/denominators. Both PNGs were visually checked
for legibility and clipping; SVGs retain editable vector text. All source reports,
raw artifacts, and frozen execution code remain unchanged.
