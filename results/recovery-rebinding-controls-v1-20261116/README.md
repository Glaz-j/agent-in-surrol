# Fixed refresh improves whole-controller outcomes; the prefix mechanism gate fails

All 72 scheduled native executions are valid, all initial states match, and
all physical injections are verified. The instrumented original exactly
matches the reused original in actions, semantic public queries, final state,
success and costs. However, **the preregistered mechanism comparison is not
admissible**: twelve primary-control executions change physical action 5,
before the displacement scheduled at step 6. The frozen audit reports
`primary_control_prefix_parity=false` and `mechanism_comparison_valid=false`.
These outcomes are descriptive comparisons of complete controllers, not a
passed experiment isolating only post-disturbance recovery. The failed gate
is retained unchanged.

The twelve prefix mismatches are the three refresh arms on BiPegTransfer,
both seeds 1802/1803, in both clean and shifted conditions. Its first combined
move ends at step 5. Refreshing the following grasp target incorporates small
ordinary scene changes before the injected displacement. The other primary
comparisons match their original pre-injection prefixes. No tolerance was
introduced after seeing the mismatch, and no case was removed.

| Fixed controller | Clean success / 6 | Shifted success / 6 | Clean steps / queries | Shifted steps / queries |
|---|---:|---:|---:|---:|
| Instrumented original | 4 | 1 | 231 / 40 | 248 / 40 |
| Simple endpoint continuation | 6 | 2 | 232 / 71 | 250 / 72 |
| Refresh before every supported move | 3 | 3 | 257 / 76 | 258 / 76 |
| Refresh before commanded open-jaw moves | 4 | 3 | 232 / 60 | 243 / 60 |
| Open-jaw refresh plus simple continuation | 6 | 5 | 233 / 91 | 244 / 91 |
| Historical controller, including action edits | 6 | 2 | 218 / 66 | 236 / 69 |

The combination gains three shifted successes over simple continuation with
no regression in this cohort. It uses six fewer physical steps but nineteen
more public queries across those six shifted episodes. On clean episodes it
has the same successes, one extra step and twenty extra queries. This is not
a cost-dominance result. One shifted NeedlePick case (`p0-s1803-shift`) succeeds
only with the combination among the four factorial arms; its prefixes match.
That individual observation does not override the failed full-study gate.

## Trace observations and the next discriminating experiment

In `p0-s1802-shift`, the original and simple controller execute identical
physical actions and fail. Open-jaw refresh updates the second move's x target
from 2.71756 to 2.73756 in simulator coordinates (world scale 5), and succeeds.
The corresponding public traces show that observations must affect the
executed target to be useful; query count alone is insufficient. This does not
establish a general causal diagnosis or a learned recovery capability.

In clean `p2-s1802`, refreshing every move recomputes `high=g1[2]+3*u` after the
object has already been lifted. The subsequent handoff target rises to
3.83633, versus 3.688 for the original; the all-refresh controller fails while
the original and open-jaw refresh succeed. Blind refresh can overwrite an
intentional reference value. The open-jaw guard is a hand-specified baseline,
not a learned solution to that distinction.

The combination still fails on shifted `p2-s1802`: after the donor releases,
neither arm reports holding the object, whereas the clean counterpart transfers
holding to the receiver. All six fixed controllers fail on this shifted case.
The clean trace also reports no receiver holding immediately before donor
release, so simply demanding that flag beforehand is not a validated fix.
This exposed failure is a candidate for bounded multi-step repair synthesis,
not proof that any proposed repair works.

First repeat the mechanism comparison with interventions activated only after
the common physical prefix, preserving the original failed audit and charging
the additional executions. Such a scheduled diagnostic must be labelled as
having a predefined intervention boundary; it is not a deployed fault detector.
Then test generated repairs against the strongest fixed refresh/continuation
control and require actual generated-code use, paired replacement evidence,
fresh programs and independent search repetitions before expansion.

## Scope and accounting

Three previously exposed programs and two development scenes per program are
evaluated under clean and +4-mm x displacement conditions. This is not the
normal 100-case benchmark or held-out transfer. There are no new model-generated
bodies, fitted applicability models, new model calls, retries or extra physical
horizon. The historical arm includes action edits and is not an isolated
refresh comparison. The frozen simple wrapper does not add endpoint recovery
to simultaneous `move_to_both` calls.

New cost: **72 native attempts, 2,882 physical steps, 812 public state queries,
zero model calls and zero invalid executions**. The prior eighteen-execution
physical preflight remains an additional cost, with twelve original episodes
reused for parity. Historical candidate discovery costs are additional.

The post-hoc paired analysis preserves the failed mechanism flag, includes all
thirty arm/condition contrasts and twelve factorial cases, and binds native
action/query traces. It introduces no new admission rule or search expansion.

Evidence: [complete frozen audit](final-audit.json),
[descriptive paired and trace analysis](paired-analysis.json),
[frozen protocol](../../docs/recovery-rebinding-controls-v1.md),
[raw native executions](../../runs/recovery-rebinding-controls-v1-20261116), and
[analysis script](../../scripts/analyze_recovery_rebinding_controls.py).
