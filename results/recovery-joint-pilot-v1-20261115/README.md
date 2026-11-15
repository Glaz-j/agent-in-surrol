# Initial recovery-body pilot: complete result

All 682 planned actual native attempts were settled and passed the complete
audit: 196 body-specific training probes/controls, 90 calibration episodes and
396 screening episodes. New physical cost was 31,778 steps and 5,828 state
queries, with no invalid execution, unknown cost or runtime model request.
Initial body generation is an additional shared cost of one Astra call and
36,261 reported tokens; historical base-program discovery is also not free.

| Screening controller | Normal / 30 | Strong / 18 | Additional perturbation / 18 | Total / 66 |
|---|---:|---:|---:|---:|
| Original | 29 | 13 | 8 | 50 |
| Actions plus simple recovery | 30 | 18 | 17 | 65 |
| Historical full recovery | 30 | 18 | 17 | 65 |
| Fixed recovery library plus learned selector | 30 | 18 | 13 | 61 |
| Calibration-selected body and fixed monitor | 30 | 18 | 17 | 65 |
| Generated recovery library plus learned selector | 30 | 18 | 13 | 61 |

The selected fixed-monitor arm (`generated_fixed` in machine-readable files)
actually selected `fixed_simple__historical`. Its score is not a gain from a
generated body. Four ECM task families use the disclosed original-code fallback;
excluding their 12 cases gives 53/54 for simple recovery and 49/54 for the two
learned selectors. This screening is not the final ten-task by ten-scene normal
benchmark, and the additional perturbation family has previous project exposure.

## What happened to the generated behavior?

The fixed and generated libraries produced identical physical actions and final
states in all 66 screening cases. The audited dispatcher/predictor reconstruction
inferred 171 continuation decisions and 12 selections of `fixed_simple`; all 12
positive-step repairs used that body. Neither generated behavior was selected.
There is no observed screening benefit from expanding the recovery library.

Relative to simple recovery, the learned controller gained zero cases and lost
four, all in the additional perturbation condition: NeedlePick on scenes 1734,
1735 and 1736, and BiPegTransfer on scene 1734. Each has an observed common
physical prefix where simple recovery acted and the learned controller did not.

The context-support correction explains only part of this problem. Offline
application of that correction selects simple recovery at the BiPegTransfer
divergence. In the three NeedlePick divergences, the negative effect leaf still
has two matching context clusters and the corrected selector still declines.
These are post-hoc decisions on exposed states, not new corrected rollouts.
The earlier two-case native calibration diagnostic therefore does not establish
that the correction resolves the screening regressions.

The next question is whether the applicability representation must distinguish
the current operation's relationship to the remaining program. Sparse negative
paired effects in one local context need not transfer to another continuation.
This is a hypothesis to test alongside preserving the strong simple baseline;
it is not an established explanation or a new contribution claim. The separately
verified late-stage regrasp mechanism remains a single positive training-scene
cluster and has not established a uniquely solvable complete task case.

See [the complete audit](final-audit.json), [the compact table](final-audit.md),
[the mechanism analysis](screening-mechanism-001.json), and
[its reproducible analyzer](../../scripts/analyze_recovery_joint_screening.py).

The [operation-aliasing diagnostic](operation-aliasing-001.json) records the
public relative geometry of the training samples and missed interventions.
Two negative PegTransfer examples behind the three NeedlePick decisions both
succeeded with and without recovery; the penalties reflect extra resource use.
Their targets lie above the cached grasp point, unlike the near-grasp targets
at those three screening divergences. This is post-hoc evidence motivating a
geometry-versus-program-context comparison, not a validated correction.
Its [analyzer](../../scripts/analyze_recovery_applicability_aliasing.py) checks
the published screening mechanism and the paired sample/model bindings.
