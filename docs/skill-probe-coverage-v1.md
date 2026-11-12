# Acquisition coverage before sequential skill learning

The running V3 factorial remains immutable. Its seed development record contains
24 valid paired interventions, but none executes a proposed version body. The
fixed delivery version completes 10/12 scenes, versus 8/12 original and learned.
Those exposed development observations motivate a sampling diagnostic, not a
held-out improvement claim.

The temporal selector can choose groups whose methods make the version guard
false. For example, the first BiPegTransfer group contains only `move_to_both`,
whereas these seed versions require `move_to`; its final gripper-only group is
also incompatible. Increasing first/farthest coverage alone need not fix this.

The new acquisition filter interprets only immutable public group structure and
the action method. Arguments, observations and within-group memory are unknown.
It excludes a site only when every method has a provably false guard; unresolved
conditions remain eligible. First/farthest selection then runs separately for
each version, within the same probe ceiling. This is potential applicability;
actual body dispatch and complete episode effects still require physical trials.

The [paired protocol](../runs/skill-probe-coverage-v1-20261113/manifest.json) compares
temporal and guard-feasible acquisition, each capped at two probes per scene and
version, on the same twelve exposed development scenes and same two Astra bodies.
Both arms pay for observed controls, full intervention continuations, fixed
versions and learned policies. Twelve original trials are shared. The ceiling is
204 native executions and zero new model requests; all prior generation remains
historical cost. This diagnostic does not replace the full factorial or the
sequential task study.

The already published continual V1 protocol has not been launched. Its temporal
selector is preserved. A subsequent protocol must explicitly freeze any selector
revision before execution; no frozen source or completed result is rewritten.

The diagnostic completed **192 native executions**, zero new model requests and
zero invalid executions, and passed the [full reconstruction audit](../results/skill-probe-coverage-v1-20261113/final-audit.json).
The [paired analysis](../results/skill-probe-coverage-v1-20261113/final-analysis.md)
reports temporal acquisition at 4/48 applied-body samples and guard-feasible
acquisition at 28/36. The latter repairs two BiPegTransfer clean scenes, and its
learned complete policy improves from 8/12 to 10/12 without regressions.
Validation uses 84 executions rather than 96. This is exposed development evidence.

The new learned policy uses 479 physical steps and 153 state queries, compared
with 485/136 for temporal learning. Thus improved completion costs 17 additional
queries. Relative to always using the delivery version, it matches 10/12 and 479
steps while reducing queries from 164 to 153. A fixed version already achieves
the same completion: these results establish acquisition coverage and conditional
reuse on this bank, not a new best task solver or held-out transfer.

The unwrapped original uses 80 queries at 8/12. The new policy's completion gain
over that baseline therefore costs 73 additional queries. The figure shows both
references; success and count axes begin at zero, and no independent-sample
confidence intervals are shown.

![Audited development coverage, deployment cost and validation executions](../results/skill-probe-coverage-v1-20261113/figures/coverage-and-cost.png)

[Editable SVG](../results/skill-probe-coverage-v1-20261113/figures/coverage-and-cost.svg)
and [source hashes](../results/skill-probe-coverage-v1-20261113/figures/provenance.json)
are provided for reuse.

Five acquisition tests cover unknown arguments/memory, operand-valued Python
short circuiting, scope/method exclusion and per-version budget limits. Every
probe plan, native prefix, full continuation, competence fit, matrix and cost claim
was reconstructed in the final audit. The original frozen factorial is preserved;
the revised full factorial and continual studies have separate protocols.

The continual reconstruction auditor additionally checks every proposal against
the exact observed task prefix, immutable candidate/version registries, empirical
calibration decisions, chronological cost prefixes and the 27 sealed checkpoint
plans. Three adversarial tests reject future-task views and skipped failed cost
claims. This is auditor implementation evidence; the full sequential run remains
outstanding.
