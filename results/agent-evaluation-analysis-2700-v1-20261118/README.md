# Full paired evaluation on 100 SurRoL scenes

The frozen schedule covers 2,700 attempts in 91 audited batches. Normal scenes contribute 1,500 attempts, rewritten instructions 500, action attenuation 500 and fresh generations 200. The last panel adds two generations to the normal high-effort run on two preselected scenes per task. The paired unit is a task and physical initial state.

The recording contains 12,257 requests, 147,243,418 known reported tokens and two requests with unknown usage. Every attempt contributes to confirmed completion. Each timing measure uses its stated observed denominator. The 2,544 confirmed completions pool different conditions and interfaces. For comparisons, use the per-configuration counts and paired effects.

| Contrast on the normal panel | Paired estimate | 95% task-stratified interval |
|---|---:|---:|
| PyRUA minus CaP, high, completion (percentage points) | +12 | +10 to +15 |
| PyRUA minus CodeAct, high, completion (percentage points) | +11 | +6 to +16 |
| PyRUA minus direct, high, requests per scene | -2.83 | -2.94 to -2.72 |
| PyRUA minus direct, high, time to physical completion (seconds) | -9.50 | -10.74 to -8.28 |

The high-effort time comparison covers 100 jointly completed pairs. All five low-to-high completion tests have Holm-adjusted p = 1.0. All ten registered wording and attenuation tests have adjusted p >= 0.117. Individual bootstrap intervals and multiplicity-adjusted tests answer different questions. The 20-cluster stability panel retains each three-verdict pattern, including six mixed CodeAct clusters and one mixed PyRUA cluster.

## Files

- [Full statistics](analysis.json), [configuration totals](configuration_summary.csv), [per-task completions](task_success.csv), [completion-time curves](completion_curves.csv), [generation triplets](generation_triplets.csv) and [observed mechanisms](mechanism_activity.csv).
- [Six figures in PDF, PNG and SVG](figures/figures.json), [figure review](visual-review.json) and [nine generated table exports](tables/tables.json).
- [Timing data and provenance](phases/phases.json), [episode timings](phases/episode_phases.csv), [configuration timings](phases/configuration_phases.csv) and [offline analysis environment](environment.json).
- [Full outcome index](../agent-evaluation-outcomes-2700-v1-20261118/README.md), [CodeAct block audit](../agent-evaluation-codeact-block-audit-2700-v1-20261118/README.md), [scoring contracts](../agent-evaluation-score-contract-v1-20261118/README.md) and [paper PDF](../../paper/evaluation/main.pdf).

## Offline reconstruction

Run from the repository root. Use new output paths. The raw evidence release is commit 45bbad9245. The plotting command requires NumPy and Matplotlib. Methods, request receipts and per-case verdicts are already recorded in the batch archives.

~~~bash
release=results/agent-evaluation-formal-v1-20261117
python scripts/analyze_agent_evaluation.py --protocol "$release/protocol.json" --releases "$release" --out NEW_ANALYSIS
python scripts/index_agent_evaluation_outcomes.py --protocol "$release/protocol.json" --releases "$release" --out NEW_OUTCOMES
python scripts/audit_agent_evaluation_codeact_blocks.py --protocol "$release/protocol.json" --releases "$release" --out NEW_CODEACT/audit.json
python scripts/summarize_agent_evaluation_phases.py --protocol "$release/protocol.json" --releases "$release" --outcomes NEW_OUTCOMES/outcomes.json --out NEW_ANALYSIS/phases
python scripts/plot_agent_evaluation.py --analysis NEW_ANALYSIS/analysis.json --out NEW_ANALYSIS/figures
python scripts/tabulate_agent_evaluation.py --analysis NEW_ANALYSIS/analysis.json --out NEW_ANALYSIS/tables
~~~

The [paper build instructions](../../paper/evaluation/README.md) join these products with the authored interpretation.
