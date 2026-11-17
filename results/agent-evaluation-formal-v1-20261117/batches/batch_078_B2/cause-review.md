# Batch 078: complete trace-linked failure review

This attenuation batch contains 30 attempts: **28 confirmed benchmark completions and two unsuccessful physical executions**. No host/provider interruption or unknown usage occurs. The ten ActiveTrack attempts pass the frozen 500-step survival rule; they are not upstream native success events. Both failures below concern manipulation tasks and are incomplete normal returns with environment steps remaining.

The [validated review JSON](cause-review.json) has SHA256
`3617ddfa3823e777fd2ea32840f7cf3bd34b203d9ff08df282730847022555ba`. See [batch findings](findings.md), the sealed [evidence archive](evidence.tar.gz), and the [frozen task-scoring contract](../../../agent-evaluation-score-contract-v1-20261118/README.md). This is partial B2 coverage, not a complete-panel ranking.

| Configuration | Steps | Remaining | Recorded ending |
|---|---:|---:|---|
| NeedleRegrasp 871004, CaP high | 28 | 22 | Receiver acquisition fails; donor retreat misses; reached lift stays unheld; guard returns |
| PegTransfer 871005, CaP high | 15 | 35 | Initial hover misses position; guard returns before first grasp attempt |

The NeedleRegrasp policy reaches its initial paired approach and receiver contact motions, but receiver closure does not establish sampled holding. Both arms are unheld after donor release. The donor retreat misses its target while the receiver stays at its local hold target; a later small receiver lift reaches but remains unheld. The policy then returns before goal transport. Feedback and the local lift retry are present.

The PegTransfer policy ends earlier: its only physical primitive is a fifteen-step hover that misses position while reaching requested yaw. The first-hover guard returns before descent, closure, lift or transfer. Later state checks and transport-correction branches exist but are not executed. This is not the same failure path as unsuccessful handoff.

Direct tools, ReAct, CodeAct and native online PyRUA succeed on both same-scene controls. These separately generated policies do not isolate the effects of individual guards, geometry or local motion budgets. All attempts retain the registered source-amendment receipts. No controller change, extended motion, horizon extension or replacement was run; unused steps do not establish recoverability.

## B2_NeedleRegrasp_s871004_cap_high_r0

The initial paired handoff approach reaches both positions and requested pitches at step 11, retaining donor arm 0 holding while receiver arm 1 is unheld. Live-state receiver hover and contact descent reach at steps 16 and 17. Twelve attenuation-window commands are exposed and changed.

Receiver closure through step 21 leaves only donor holding. Donor opening through step 22 leaves both arms unheld. Paired donor retreat and closed-jaw receiver hold end at step 27: the donor misses its position target (final_dist=0.002359898910658968), while the receiver reaches its local position target. Both arms remain unheld. Thus neither pre-release closure nor post-release/retreat states establish a receiver grasp.

The policy detects that receiver holding is false and attempts a small closed-jaw lift, capped at the specified ceiling. This lift reaches at step 28 but both arms remain unheld. The guard at lines 129-131 reports no established receiving grasp and returns before goal transport. Feedback and a local lift retry are present; they do not complete the handoff or task.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 22 steps remaining, goal_dist=0.33618 and no truncation. One policy-generation request reports 12,958 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after failed receiver acquisition, unsuccessful donor retreat and a reached but unheld receiver lift, not horizon exhaustion.

ReAct and native online PyRUA succeed on this same initial scene. Separately generated policies do not isolate the effects of receiver offsets, donor release, retreat or lift limits. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_PegTransfer_s871005_cap_high_r0

The only physical primitive is the initial open-jaw hover, capped at fifteen environment steps and using explicit position tolerance 0.002. It ends at step 15 with reached=false (final_dist=0.019132097675541613) while requested yaw is reached. Holding remains false. Twelve attenuation-window commands are exposed and changed.

The guard at lines 38-39 returns from the generated policy after the unsuccessful hover. No descent, closure, lift, transport or release executes. Later state checks and transport-correction branches exist but are not reached; their presence is not evidence of successful recovery in this trajectory.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 35 steps remaining, goal_dist=0.47667 and no truncation. One policy-generation request reports 11,805 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return before source pickup, distinct from the NeedleRegrasp failure in this batch after donor release.

Direct tools, ReAct, CodeAct and native online PyRUA succeed on this same initial scene. Separately generated policies do not isolate the effect of the first-hover limit or guard. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.
