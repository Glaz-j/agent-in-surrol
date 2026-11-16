# SurRoL agent evaluation: analysis and paper plan

This analysis plan implements the approved [work plan](surrol-agent-evaluation-workplan-v1-20261117.md). It is written before the new formal test scenes are instantiated. Development outcomes verify implementation and estimate resources; they do not enter the formal result tables.

## Claims and units

The paper evaluates five Astra-powered agent interfaces on the ten fixed native SurRoL tasks. It does not claim a new agent algorithm, learned visual manipulation, clinical validity, or general superiority across environments.

An instance is a task and initial scene, not an English question. B0 contains 100 instances (10 tasks by 10 fresh scene seeds). Each method/effort configuration gets the same 100 initial states. B1 and B2 reuse these states with one controlled change; B3 repeats online generation on a preselected subset. The total 2,700 episodes are not 2,700 independent problems.

Every method starts with a fresh conversation and workspace. No test outcome updates prompts, helper libraries, or skills for subsequent cases. The native PyRUA comparison remains online; neither replayed programs nor old recovery experiments can fill a formal table cell.

## Required matrices

| Panel | Controlled comparison | Formal episodes |
|---|---|---:|
| B0 | 100 scenes, five methods, low/medium/high | 1,500 |
| B1 | Same 100 scenes, one equivalent wording each, five methods at high | 500 |
| B2 | Same 100 scenes, one globally calibrated attenuation condition, five methods at high | 500 |
| B3 | Two preselected scenes per task, two additional fresh generations, five methods at high | 200 |

B3 uses the corresponding B0-high attempt as repetition one. Report three outcomes per selected scene. Do not present B3 as three repeats of all 100 scenes.

AGP requires a distinct, faithful mechanism and an implementation review before inclusion. ASPIRE and GEPA are optional learning panels, with separate development costs and frozen test-time artifacts. They are not prerequisites for this first paper.

## Primary endpoints and missingness

1. **Task completion:** the native environment verdict, with the documented ActiveTrack horizon criterion. Model self-reported completion is a separate field. Count all attempted episodes; do not remove unsuccessful policies, timeouts or provider failures.
2. **Resource use:** client requests (including helper generation and finalization), uncached input, cached input, output and reported reasoning tokens. Reasoning tokens included in output must not be added a second time. Retain unknown usage as unknown. Upstream retries invisible to the client are not asserted to be zero.
3. **Time:** wall time from the first model request to physical success, model-protocol completion, and whole process completion. Report model-request wait separately from simulator/tool time without identifying it as internal reasoning time.

An unattempted case is missing, not a failure or a free zero-cost success. Each table shows planned, attempted, valid task verdicts, infrastructure failures and unknown accounting. Stop/restart receipts retain the first attempt. A diagnostic rerun cannot silently replace a failed formal attempt.

If all provider usage is observed, show total resource use across all attempts and resource use per completed task (total divided by successes). When no task succeeds this ratio is undefined. If usage is incomplete, show the known subtotal and count of unknown attempts; avoid exact cost claims.

Without a verified tariff, report the cost vector and the formula

`cost = uncached_input * p_input + cached_input * p_cache + output * p_output`

with compatible units. Do not treat total tokens as billed cost. Reasoning effort is a requested service configuration supported by the probe evidence; the study does not independently verify all upstream engine settings.

## Pairing and uncertainty

- Show per-task completion counts and the aggregate over the fixed ten-task suite. Equal task sizes make aggregate and task-macro success rates coincide, but retain both definitions for incomplete batches.
- For each paired comparison, report the success-rate difference, the two discordant counts, and a paired interval obtained by resampling scenes within each task. Use 10,000 bootstrap draws with a fixed analysis RNG seed recorded in the generated report. This conditions on these ten tasks; it does not estimate generalization to unseen task families.
- Use two-sided exact McNemar tests for binary paired outcomes. Define three prespecified comparison families: framework comparisons (PyRUA versus each other method at each of three efforts: 12); effort comparisons (low versus high within each method: 5); robustness comparisons (B1 or B2 versus paired B0-high within each method: 10). Apply Holm adjustment within each family. Medium and other pairwise contrasts are descriptive unless explicitly labeled exploratory.
- An all-success paired sample has no discordant outcomes; a degenerate empirical bootstrap interval is not proof of equivalence. Show completion-count uncertainty and explicitly avoid an unpowered noninferiority claim. No noninferiority margin has been registered.
- For use/time comparisons, show paired effect estimates and bootstrap intervals using the same task-stratified scene resampling. Present raw totals, medians and P90 as well. Treat p-values for these secondary analyses as exploratory; do not hunt for a winning endpoint.
- Do not resample B1/B2 versions or B3 repeats as independent scenes. For B3, keep the three attempts of each scene together when summarizing variability. Report all three-bit outcome patterns, mean repeat success and scenes with inconsistent outcomes.

## Efficiency and failure handling

Success-only latency can favor methods that fail on difficult cases. Accordingly, the main efficiency figure combines completion rate with all-attempt resource use. A second figure plots cumulative fraction of attempted episodes that have physically succeeded by each elapsed-time threshold, up to the common 900-second agent budget; unsuccessful episodes do not acquire a success time. Infrastructure errors remain visible as a separate breakdown.

Show successful-episode latency only as a labeled conditional statistic. For methods with different success sets, it is not a standalone speedup claim. A 900-second failure penalty may be displayed as a sensitivity analysis, clearly labeled as a scoring convention rather than observed runtime.

Execution order must interleave configurations within scene blocks using a frozen, reproducible schedule. Record start time, runtime versions, service route, requested effort and observed cache usage. Do not claim cold-cache results merely because a workspace is fresh. Blocked ordering reduces, but cannot eliminate, temporal service effects.

## Failure coding

First classify the machine-observable stopping condition: native task failure, invalid action/code, exhausted environment horizon, exhausted model/time budget, provider error, or host/process error. A code error followed by successful repair is an intermediate event, not an episode failure.

Then inspect failed traces for descriptive causes: missing/stale state, incorrect target or geometry, unsuccessful physical execution, repeated ineffective actions, code/interface misuse, or insufficient evidence. Retain multiple contributing labels and an unresolved category. Do not infer a model's private reasoning from a final mistake. Keep classification records linked to trace evidence; manually chosen examples illustrate, but do not replace, complete counts.

## Paper narrative and required exhibits

| Paper section | Purpose | Required evidence |
|---|---|---|
| Introduction | Ask whether strong code agents saturate this interface and what additional reasoning costs | Research questions, scope, no unobserved result claims |
| Related work | Distinguish direct tools, ReAct, hierarchical program generation, interactive code and native PyRUA | Pinned method cards and original sources |
| Evaluation protocol | Explain common information, action primitives, budgets, environment and service | Interface disclosure, source hashes, scenario manifests |
| Normal-task results | Compare completion and expense without preselecting a winner | Table: 15 configurations; task-by-configuration heatmap |
| Reasoning effort | Measure the return from additional inference | Paired effort changes, usage buckets, completion-versus-time curves |
| Robustness and stability | Test wording, execution deficit and repeated generation separately | Paired B1/B2 changes; B3 per-scene repeat patterns |
| Failure analysis | Explain differences supported by traces | All failure counts and representative linked cases |
| Discussion | Give configuration advice bounded by observed tradeoffs | Explicit interface dependence, small-sample ceiling effects and service limits |
| Appendix/artifacts | Make the comparison reproducible | Complete prompts, adapters, calibration, source/seed provenance, raw receipts, analysis commands |

Required figures are generated from audited episode tables, with a machine-readable table beside each figure. Use vector PDF/SVG for publication and PNG previews. Include denominators, units, panel labels and uncertainty where meaningful. Avoid decorative radar charts and composite scores with arbitrary weights.

The conclusion follows the measured result: equal success with different expenses, a clear framework gap, or saturation across all methods are all valid outcomes. The paper does not require demonstrating that PyRUA wins or inventing a more complex algorithm.
