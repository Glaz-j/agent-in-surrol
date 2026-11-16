# Batch 016: descriptive review of unsuccessful attempts

This complete batch contains 30 attempts across ActiveTrack seed 871008 and BiPegTransfer seed 871002. All 15 ActiveTrack configurations and 13 BiPegTransfer configurations succeed. The two unsuccessful attempts are CaP-medium and CaP-high on BiPegTransfer; neither reports an infrastructure failure. These observations describe this batch, not a complete framework or reasoning-effort ranking.

The [machine-readable review](cause-review.json) covers both failures and binds the annotations to sealed results, source hashes, trace pointers and generated-code line locations. Validation establishes provenance and coverage, not counterfactual causation.

## BiPegTransfer, seed 871002

| Configuration | Environment steps | Remaining steps | Observed behavior |
|---|---:|---:|---|
| CaP, medium | 18 | 32 | Paired approach uses 12 steps; the source arm reports incomplete motion. A six-step open-gripper descent also reports reached=false and angle_reached=false. The generated policy returns at lines 59–60, before source-gripper closure on line 61. |
| CaP, high | 18 | 32 | Paired approach and subsequent descent use the same 12+6 step allocation. The descent reports incomplete motion; the guard at lines 69–70 returns before source-gripper closure on line 72. |

For medium, the descent's final position residual is 0.00214231431285793 in the reported world coordinates and its angle error is -0.3783347983734364. For high, the corresponding values are 0.0021424678072116763 and -0.3783201965885188. The reviews retain both residuals and the completion flags; they do not attribute failure exclusively to angular alignment.

Both traces contain live state queries and two movement primitives. Neither contains a gripper-close call, lift, handoff or delivery. At the final state neither arm holds the object, native success is false, and 32 environment steps remain. Both Python execution and the subsequent finish tool return normally. Each episode uses one successful policy-generation request, with fully reported usage: 11,968 total tokens for medium and 12,609 for high.

## Interpretation

These are early returns after a failed local motion-completion check, rather than horizon exhaustion or failed handoff. The programs include observations and explicit feedback checks; their normal return does not establish physical task completion. The traces do not prove that a longer local budget, a different pose or a relaxed check would succeed. No repair or replacement attempt was run, and both failures remain in the aggregate with their full reported usage.
