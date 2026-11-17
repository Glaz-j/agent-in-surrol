# Batch 080: complete trace-linked failure review

This attenuation batch contains 30 attempts: **26 confirmed benchmark completions and four unsuccessful physical executions**. No host/provider interruption or unknown usage occurs. All fifteen ActiveTrack attempts pass the frozen fixed-horizon survival rule, rather than an upstream native success event. Each manipulation failure below is an incomplete normal return with steps remaining and no global-horizon truncation.

The [validated review JSON](cause-review.json) has SHA256
`bfe600f70ff07efb75a9462ce460a63f0c82be32d1926e0f1134e662c0b95a54`. See [batch findings](findings.md), the sealed [evidence archive](evidence.tar.gz) and the [task-scoring contract](../../../agent-evaluation-score-contract-v1-20261118/README.md). This is partial B2 coverage, not a complete-panel ranking.

| Configuration | Steps | Remaining | Recorded ending |
|---|---:|---:|---|
| BiPegTransfer 871000, CodeAct high | 47 | 3 | Source pickup succeeds; receiver acquisition never recorded; repeated handoff and live-state recovery remain unheld |
| NeedleRegrasp 871009, ReAct high | 38 | 12 | Failed handoff; donor retreat and later eight-step receiver recovery miss |
| NeedleRegrasp 871009, CaP high | 29 | 21 | Local motions reach; post-release receiver reclosure remains unheld; guard returns |
| NeedleRegrasp 871009, Direct tools high | 38 | 12 | Reached receiver contact fails to establish handoff; donor retreat and recovery miss |

The CodeAct received responses contain byte-identical state-only, carry, handoff and recovery pairs; all ten received blocks map exactly to ten executed cells. Repeated carry adds zero steps. Crucially, the first donor release already leaves both arms unheld before the repeated handoff block, and no sampled endpoint records receiver holding. This is not evidence that repetition destroyed an established receiver grasp. Recovery blocks refresh state and grasp point, so byte-identical code produces different target poses. The first recovery approach reaches position but misses yaw; the second reaches both, yet neither closure establishes holding. Model-versus-proxy origin of received repetition remains unresolved.

On NeedleRegrasp 871009, ReAct uses three recorded visible planning actions and performs a later recovery approach. Direct tools also attempts recovery, with different corrections and targets. CaP instead retries closure after its reached motions and exits at a holding guard. These are distinct unsuccessful paths with feedback present. Native online PyRUA and CodeAct succeed on this same initial scene. On BiPegTransfer 871000, all four other methods succeed.

Model assertions that the post-release needle is unreachable or remaining steps are insufficient are retained separately from observed failed local motions. No alternate recovery, deduplicated controller, extended motion, horizon extension or replacement was tested. All attempts retain the registered source-amendment receipts. These descriptive reviews establish trace provenance, not counterfactual causes or recoverability.

## B2_BiPegTransfer_s871000_codeact_high_r0

The first response contains two byte-identical state-only blocks, matching cells 001 and 002; these are not repeated physical actions. Donor arm 1 source pickup executes in the next response: descent misses at step 13, closure through step 16 remains unheld, and closed-jaw lift reaches at step 21 with donor holding=true. Twelve attenuation-window commands are exposed and changed.

The third received response contains two byte-identical carry-to-handoff blocks, mapping to cells 005 and 006. The first reaches at step 26 retaining donor holding; the repeated carry advances zero further environment steps and retains donor holding. This repetition is not evidence of physical damage.

The fourth response contains two byte-identical handoff blocks, mapping to cells 007 and 008; each refreshes the current receiver grasp point. In the first, receiver hover/descent reach at steps 27/29, closure through step 32 leaves only donor holding, and donor opening through step 33 leaves both arms unheld. In the repeated block, open-jaw hover/descent reach at steps 34/36, closure ends at step 39 and donor opening at step 40, still with both arms unheld. No sampled primitive-end state establishes receiver holding before or after repetition, so this is not recorded destruction of an already established receiver grasp.

The fifth response contains two byte-identical recovery blocks, mapping to cells 009 and 010. Each refreshes state and grasp point, so executed target positions and requested yaws differ. The first approach reaches position at step 44 but misses requested yaw, and one closure step ends at step 45 unheld. The second approach reaches position and yaw at step 46, followed by closure at step 47 still unheld. No recovery lift or goal delivery executes.

All ten received execute blocks map exactly and in order to the ten normally returning Python cells; finish also returns normally. Native success is false at step 47 with three steps left, goal_dist=0.25764 and no truncation. Six online requests report 85,675 tokens with complete usage and no provider interruption. This is an incomplete normal return after successful source pickup, unsuccessful receiver handoff and unsuccessful live-state recovery, not horizon exhaustion. The model explanation that three steps are insufficient is not a counterfactual feasibility test. Received repetition has unresolved model-versus-proxy origin; no deduplicated controller, modified policy, extended horizon or replacement was run.

## B2_NeedleRegrasp_s871009_react_high_r0

The ReAct trajectory contains three explicit think actions at tool indices 2, 7 and 14; each advances zero environment steps. The initial paired approach ends at step 14 with donor position missed, receiver position reached and both requested pitches reached, while donor arm 0 holds. Twelve attenuation-window commands are exposed and changed.

A no-angle-target paired correction reaches donor position but misses receiver position at step 19. Receiver hover again misses at step 21, followed by a reached no-angle-target contact descent at step 22. Such no-angle-target angle_reached returns are not an independent check of the originally requested pitch. Receiver closure through step 25 leaves only donor holding; donor opening at step 26 leaves both arms unheld.

Donor retreat misses its local target at step 30 (final_dist=0.013439898927564833). After another state read and explicit planning action, an eight-step open-jaw receiver recovery approach ends at step 38 with reached=false and final_dist=0.13523180112347294; neither arm holds. No recovery closure, lift or goal delivery follows. No sampled primitive-end state establishes receiver holding.

All seventeen state/planning/physical tool turns and finish return normally. Native success is false at step 38 with twelve steps remaining, goal_dist=0.36903 and no truncation. Eighteen online requests report 238,224 tokens with complete usage and no provider interruption. This is an incomplete online normal return after failed handoff and an unsuccessful recovery approach, not absence of explicit reasoning/feedback or global horizon exhaustion.

The finish asserts that the needle is below reachable workspace and recovery stalled at the lower limit. The review records the failed target and observed endpoint without treating one local motion or the model statement as a general feasibility proof. Native online PyRUA succeeds on the same initial scene; separately generated policies do not isolate the physical causes of this failure. No modified controller, alternative recovery, extended local motion, horizon extension or replacement was run.

## B2_NeedleRegrasp_s871009_cap_high_r0

The initial paired handoff approach reaches both position targets and requested pitches at step 13, retaining donor arm 0 holding while receiver arm 1 is unheld. Live-state receiver hover and contact descent reach at steps 18 and 19. Twelve attenuation-window commands are exposed and changed. All executed motion primitives in this trajectory report reached=true.

Receiver closure through step 22 leaves only donor holding. Two-step donor opening leaves both arms unheld at step 24. Paired donor retreat and closed-jaw receiver hold reach both targets at step 27, but neither arm holds. No sampled primitive-end state establishes receiver holding, including after donor release and retreat.

The policy explicitly checks holding and retries receiver closure for two more steps, ending at step 29 still unheld. It then prints Receiver did not establish a grasp and returns through lines 110-112 before any receiver recovery lift, approach change or goal delivery. This retry is present but unsuccessful; its path differs from the same-scene ReAct attempt that executes a later eight-step recovery approach.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 21 steps remaining, goal_dist=0.41295 and no truncation. One policy-generation request reports 13,065 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after failed handoff and unsuccessful reclosure despite reached local motions, not horizon exhaustion or absence of state feedback.

Native online PyRUA succeeds on the same initial scene. Separately generated policies do not isolate the effects of contact geometry, donor release or the particular retry. No changed policy, additional repositioning/lift, extended motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_NeedleRegrasp_s871009_direct_high_r0

The first paired approach ends at step 14 with donor position missed, receiver position reached and both requested pitches reached, retaining donor holding. Twelve attenuation-window commands are exposed and changed. A four-step paired correction through step 18 reaches donor position while receiver position is still not reached; both requested pitches report reached.

Fresh-state receiver hover and contact descent both reach their position and requested pitch targets at steps 19 and 20. Receiver closure through step 24 nevertheless leaves only donor holding. Donor opening at step 25 leaves both arms unheld. No sampled primitive-end state establishes receiver holding; geometric approach convergence does not establish handoff.

Donor retreat ends at step 30 not reached (final_dist=0.013500375755245639). After a state read, an eight-step open-jaw receiver recovery approach ends at step 38 with position reached=false (final_dist=0.14050110515520356) while requested pitch is reached; both arms remain unheld. No recovery closure, lift or delivery follows. The agent returns a failure finish rather than exhausting the global horizon.

All fourteen state/physical tool turns and finish return normally. Native success is false with twelve steps remaining, goal_dist=0.39463 and no truncation. Fifteen online requests report 195,436 tokens with complete usage and no provider interruption. This is an incomplete online normal return after failed handoff and unsuccessful recovery approach; it differs from the same-scene CaP reclosure-only retry and from ReAct in the specific corrections, targets and planning structure.

The finish asserts that the needle fell below reachable workspace and recovery is impossible. The review records the unsuccessful target and endpoint without treating one local recovery motion or the model assertion as a general feasibility proof. Native online PyRUA succeeds on the same initial scene. No modified controller, alternative recovery, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.
