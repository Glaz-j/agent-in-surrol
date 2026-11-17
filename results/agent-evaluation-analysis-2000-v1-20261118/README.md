# Complete normal and wording panels: 2000 audited attempts

This descriptive snapshot binds published batches 000--066 at data-release
commit `aaa3cdfc2e`. The normal panel (B0, 1,500 attempts) and equivalent-wording
panel (B1, 500 attempts) are complete. Execution attenuation and additional
fresh generations remain outside this snapshot. The registered study requires
2,700 attempts over 100 underlying scene instances, not 2,700 independent scenes.

There are 1,900 confirmed native successes, 98 unsuccessful physical executions,
one provider interruption and one host startup failure with an unknown native
verdict. All attempts stay in the denominator. The release records 8,902 client
requests and 106,526,779 known reported tokens; one interrupted request has
unknown usage. All 100 scene IDs have distinct verified physical states within
task. Cross-panel state, information and runtime comparisons are independently
checked under the registered source amendment.

## Descriptive completion counts

| Method | B0 low | B0 medium | B0 high | B1 high | B1 unknown native verdicts |
|---|---:|---:|---:|---:|---:|
| Direct tools | 99/100 | 98/100 | 100/100 | 100/100 | 0 |
| ReAct | 98/100 | 100/100 | 99/100 | 100/100 | 0 |
| Code as Policies | 87/100 | 87/100 | 88/100 | 87/100 | 0 |
| CodeAct | 94/100 | 97/100 | 89/100 | 79/100 | 1 |
| Native online PyRUA | 99/100 | 100/100 | 100/100 | 99/100 | 0 |

The B1 CodeAct count includes 79 confirmed successes, 20 physical failures and
one unknown native verdict after a host startup failure. That failure precedes
environment construction and model use; it is not evidence of wording-sensitive
control behavior. Comparisons of B0 and B1 are paired by scene, but their model
generations are fresh and stochastic. The table alone does not isolate a causal
effect of wording. Prespecified confirmatory comparisons remain withheld until
the complete registered matrix is audited.

At requested high effort, the B0 PyRUA and direct-tool configurations both
complete 100 scenes, using 397 and 680 client requests. In B1, they use 393 and
676 requests and confirm 99 and 100 completions. Usage and timing are available
for all configurations in the machine-readable tables. These counts describe
the disclosed structured-state interface and Astra service route.

## Data, tables and figures

- [Analysis JSON](analysis.json): configuration denominators, source identities and batch provenance.
- [Configuration summary](configuration_summary.csv): success, usage, requests and observed timing.
- [Task counts](task_success.csv) and [completion curves](completion_curves.csv): figure inputs.
- [Figure manifest](figures/figures.json): analysis, plotting source and exported PDF/SVG/PNG hashes.
- Normal-panel figures: [task completion](figures/task_success.pdf), [usage buckets](figures/usage_buckets.pdf) and [physical completion curves](figures/completion_time.pdf).
- [Table manifest](tables/tables.json): analysis, generator and LaTeX hashes.
- Generated tables: [normal outcomes](tables/b0-outcomes.tex), [normal usage](tables/b0-usage.tex), and [robustness-panel coverage and outcomes](tables/robustness-outcomes.tex).
- [Outcome and review index](../agent-evaluation-outcomes-2000-v1-20261118/README.md): all required reviews and stopping conditions.

The three figures describe B0; their footer identifies the full-suite snapshot.
B1 outcomes are in the robustness table. The unobserved B2 rows are missing
coverage, not failures. The paired-comparison table intentionally has no result
rows. Missing generation triplets are not treated as observed failures.

Timing distinguishes observed protocol returns from physical completion
conditional on success; curves retain every attempt in the denominator.
Usage separates uncached input, cached input and output. Reported reasoning
is a subset of output. The interrupted request is not assigned zero usage;
affected bars are marked unknown and incomplete table subtotals carry a dagger.
No verified price tariff is assumed.

## Operational evidence

The [host review](../agent-evaluation-host-review-batch050-v1-20261117/README.md)
preserves the unreplaced startup failure. Its narrowly scoped
[ECM language-cache amendment](../agent-evaluation-formal-v1-20261117/amendments/ecm-language-cache-v1.json)
applies from registered case index 1506. Validation checks preserve the earlier
attempts and verify unchanged physical behavior without model calls.

The [context-normalization review](../agent-evaluation-context-normalization-review-v1-20261117/README.md)
documents an audit-only correction: equivalent instructions containing an
apostrophe change Python representation quotes. The correction restores the
authoritative instruction line before comparing the remaining context. It does
not change prompts, agent behavior, raw records or physical fingerprints.

The [complete B0 CodeAct audit](../agent-evaluation-codeact-block-audit-1500-v1-20261117/README.md)
contains 300 attempts. Its repeated-block counts are strictly byte based and
are not presented as counts for all 2,000 attempts. The
[proxy source review](../agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md)
records message concatenation without establishing the upstream origin of
repeated code. Trace-linked descriptions distinguish received repetition,
executed actions, geometric completion, holding state and native success.

## Reproduction

Use the committed scripts against the release at `aaa3cdfc2e`, which contains
exactly batches 000--066, and choose fresh output directories:

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_67_BATCH_RELEASE \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/figures
python scripts/tabulate_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/tables --interim
```

Figures use the pinned WSL environment (NumPy 1.26.4, Matplotlib 3.11.2).
The [working manuscript](../../paper/evaluation/README.md) now explicitly binds
this 2,000-attempt snapshot and discloses the operational deviations. Newer
repository batches do not silently enter that PDF. Earlier analysis snapshots
remain immutable; the prior B0-only PDF is retained in Git history.
