# Batch 050: complete trace-linked review

This first B1 batch contains 30 attempts over six registered scenes, all at
requested high effort: **25 native successes, four unsuccessful physical
executions and one host startup error with an unknown native verdict**.
All five non-success/unknown attempts have source-verified reviews.

The [validated review JSON](cause-review.json) is bound by SHA256
`0e9005129270f775be93cf9ac2386fa7a8fffdd063aa3941465a5ed26c1d35b5`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). This is partial B1 coverage, not the
complete 500-attempt wording panel or a full-suite framework ranking.

| Case | Environment steps | Remaining steps | Observable ending |
|---|---:|---:|---|
| ActiveTrack 871009, CodeAct high | 0 | Not observed | Host startup error; native verdict unknown |
| BiPegTransfer 871004, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871008, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871000, CodeAct high | 46 | 4 | Incomplete normal return |
| BiPegTransfer 871000, CaP high | 45 | 5 | Incomplete normal return |

The startup error precedes card creation and model transport. It submits no
model request and remains in the denominator. The
[operational review](../../../agent-evaluation-host-review-batch050-v1-20261117/README.md)
and [registered source amendment](../../amendments/README.md) retain its original
receipts and the non-model compatibility validation. Only unattempted cases
resume with per-case source receipts; no attempt is replaced.

The physical failures have different observed sequences. The 871004 and 871000
CodeAct attempts establish receiver holding after donor release, then lose it
during repeated open-jaw receiver approaches. The 871008 attempt does not
establish that first handoff, later recovers holding, and loses it during a
position-reaching transport. CaP reaches transport and executes release/settling
but retains final object error. These distinctions prevent a pre-release
constraint flag or a position-reaching primitive from being mistaken for a
native task verdict. Remaining steps do not prove a successful counterfactual.

## B1_ActiveTrack_s871009_codeact_high_r0

The host stops with AttributeError during B1 instruction substitution, before the task card, native initial fingerprints or model transport is created. The recorded stack locates run_episode and parent apply_instruction line 35.

The independently audited request count is zero and the recorded environment step count is zero. No final native-state observation exists, so the native verdict is unknown. The host result success=false is a placeholder and is not treated as an observed physical task failure.

The original failed attempt and dispatcher stop receipt are retained. A separate forty-check development-only validation reproduces the ECM optional-cache mismatch and verifies its compatibility correction. The registered source amendment applies only to subsequent unattempted cases; this attempt is not replaced.

## B1_BiPegTransfer_s871004_codeact_high_r0

The donor lift reaches at step 21 and establishes holding. Handoff carry, receiver hover and descent reach at steps 23, 24 and 26. Receiver closure through step 29 leaves receiver holding=false while the donor still holds; after donor release at step 31, receiver holding=true and donor holding=false. This is an established handoff despite the pre-release receiver flag.

The third received response contains two byte-identical handoff execute blocks, matching executed cells 005 and 006. In the repeated block the donor carry reaches with zero additional steps at step 31. The receiver then approaches its refreshed hover target with open jaws, reaches at step 32 and loses holding. Repeated descent ends at step 36 without reaching (final_dist=0.10712832497978064); closure through step 39 and donor release through step 41 leave both arms unheld.

A fresh-state recovery approaches and descends at steps 43 and 44, then lifts at step 46 with receiver holding=true. The subsequent transport reaches step 49 while still holding but reports reached=false with final_dist=0.004193183396314162. One remaining opening step exhausts the horizon at step 50; both arms are unheld, native success is false and the recorded goal_dist is 0.05921.

All eight Python turns and finish return normally. Five online requests have 69,974 reported tokens with no unknown usage or provider failure. This is unsuccessful horizon exhaustion after repeated handoff and recovery, not a host startup error or a failed initial handoff.

Repetition is already present in the received service payload. These records do not establish whether upstream model generation or proxy transformation produced it. No deduplicated control policy, replacement or counterfactual was run.

## B1_BiPegTransfer_s871008_codeact_high_r0

The donor lift reaches at step 17 and establishes holding; carry to the handoff reaches at step 24 while still holding. Receiver hover and descent reach at steps 25 and 27. Receiver closure through step 30 leaves receiver holding=false while donor holding=true. After donor release at step 31 both arms are unheld, so this first handoff does not establish receiver holding.

The fourth received response contains two byte-identical receiver-approach, closure and donor-release execute blocks, matching executed cells 006 and 007. The repeated receiver hover and descent reach at steps 32 and 34 with refreshed grasp coordinates, but closure through step 37 and donor release through step 38 leave both arms unheld. The repeated block does not destroy a previously established receiver grasp in this case.

A fresh-state recovery approach reaches at step 41; closure through step 43 is unheld, and the closed-jaw lift reaches at step 45 with receiver holding=true. The subsequent closed-jaw transport reaches its tool target at step 49 (final_dist=2.4369076034218282e-05), but its terminal state has holding=false. Opening for the remaining one step exhausts the horizon at step 50 without native success. The trace establishes loss of holding during transport, without isolating its mechanical cause.

All nine Python turns and finish return normally. Six online requests have 83,622 reported tokens with no unknown usage or provider failure. This is unsuccessful horizon exhaustion after failed handoff, repeated receiver actions and recovery, not a startup error.

The repeated receiver blocks are present in the received service payload. These records do not distinguish upstream model generation from proxy transformation. No modified policy, replacement or counterfactual was run.

## B1_BiPegTransfer_s871000_codeact_high_r0

The donor lift reaches at step 17 and establishes holding. A donor carry reaches the handoff at step 21. The third received response contains two identical donor-carry blocks (executed cells 005 and 006); the second carry uses zero additional environment steps. This repeated movement does not itself consume physical budget.

Receiver hover and descent reach at steps 22 and 24. Receiver closure through step 27 leaves receiver holding=false while donor holding=true; after donor release at step 29 receiver holding=true and donor holding=false, establishing a handoff.

The fourth received response contains two byte-identical receiver-approach, closure and donor-release blocks, matching cells 007 and 008. The repeated open-jaw hover reaches at step 30 and receiver holding becomes false. Repeated descent ends at step 34 without reaching (final_dist=0.07877706408917032); closure through step 37 and donor release through step 39 leave both arms unheld.

A fresh-state recovery approach ends at step 42 with reached=true but angle_reached=false (angle_error=0.10508155885964898). Closure through step 44 and a position-reaching lift through step 46 leave receiver holding=false. Cell 010 guards delivery on holding; the carry and release branch is skipped. The record does not isolate which recovery parameter caused the failed grasp.

Native success is false at step 46 with four steps remaining and no horizon truncation. All ten Python turns and finish return normally. Six online requests have 84,750 reported tokens with no unknown usage or provider failure. This is an incomplete normal return after loss and unsuccessful recovery, not horizon exhaustion. The remaining step count does not prove a successful counterfactual recovery.

The duplicate blocks are present in the received service payload. The available records do not determine whether upstream model generation or proxy transformation produced them. No modified policy, replacement or counterfactual was run.

## B1_BiPegTransfer_s871000_cap_high_r0

The donor lift reaches at step 16 and establishes holding. Paired staging reaches at step 20. Receiver hover requires zero additional environment steps and receiver descent reaches at step 22. Receiver closure through step 25 leaves receiver holding=false while the donor holds; donor release at step 26 leaves both flags false. During the subsequent paired receiver lift and donor retreat, both motions reach at step 28 and receiver holding becomes true.

The receiver transport reaches its tool target at step 35 while holding. The optional corrective-move branch issues no additional motion before release. The program opens for six steps through step 41 and then four more through step 45. Native success remains false; final goal_dist=0.07193, both arms are unheld, and five environment steps remain.

The generated policy completes its delivery/release path rather than exiting the earlier handoff holding guard. Position-reaching tool results and an established receiver grasp therefore do not imply successful final object placement. The records do not isolate a particular geometric or settling cause for the final error.

One policy-generation request has 12,954 reported tokens, no helper-generation or outer repair request, complete usage and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after placement and settling, not horizon exhaustion or a host startup error. No modified policy or replacement was run.
