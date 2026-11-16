# Batch 009: descriptive review of unsuccessful attempts

This complete batch has 30 attempts: 25 native successes, four physical task failures, and one service interruption. It contains two scene instances. This review accompanies the complete batch audit and covers every unsuccessful or unknown native outcome listed in `cause-review.json`. Each annotation is bound to the sealed result, source hashes and exact evidence locations. Validation establishes provenance and coverage, not counterfactual causation. This batch is not a full method ranking.

## PegTransfer, seed 871001: repeated received CodeAct-high blocks

The second service response contains two byte-identical descend-close-lift blocks. The three received assistant responses match the transcript, and all three complete executable blocks match the executed workspace cells in order. The local adapter does not add a duplicate execution.

The first approach consumes ten steps. The first grasp-and-lift establishes holding at step 32. The repeated open-gripper descent is followed by holding=false at step 42; the subsequent close and lift exhaust the 50-step horizon without success. All tool executions return normally.

The duplication is visible at the service-response boundary. Its origin cannot be assigned to model generation versus upstream proxy handling from the available records. The [pinned proxy source review](../../../agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md) explains a message-concatenation ambiguity, not a proven cause of this episode. No deduplication counterfactual was run.

## NeedleRegrasp, seed 871009: three CaP outcomes

All three requested reasoning configurations fail this scene with no tool exception, provider failure or host error. They nevertheless generate different feedback and termination behavior:

| Configuration | Environment steps | Remaining steps | Observed behavior |
|---|---:|---:|---|
| low | 22 | 28 | Receiver close, donor release and retreat do not establish receiver holding. A short lift reaches its pose; the holding check remains false and the program returns. |
| medium | 50 | 0 | Neither arm holds after donor release. The program reads holding but the later delivery loop does not guard on it; three empty delivery moves consume 12, 12 and 2 steps. |
| high | 23 | 27 | After failed handoff, an extra close and short lift still do not establish receiver holding. The program returns after checking holding. |

Low and high contain local feedback and recovery attempts. Their failures are not evidence that CaP has no feedback control or that the environment horizon was exhausted. Medium instead consumes the horizon following an observed failed handoff. A pre-release receiver holding=false indicator alone is not sufficient to establish failure: a [successful earlier PyRUA case](../batch_004_B0/cause-review.md) had the same indicator before donor release and holding=true afterward. These observations do not isolate a causal effect of reasoning effort or establish a sufficient repair.

## NeedleRegrasp, seed 871009: CodeAct-low service interruption

The first request completes with 10,710 reported total tokens. The second returns HTTP 408 after 493.69 seconds, with an upstream stream-closure error and no usage. No physical action has been executed. Native success is false at step zero, but the policy is interrupted by the service rather than evaluated to normal completion.

The formal attempt remains in the denominator and its missing usage remains unknown. The dispatcher stops and a separate minimal, non-scene Astra diagnostic succeeds (312 total tokens), after which only never-attempted cases continue. No attempted case is rerun. See the [service review and diagnostic evidence](../../../agent-evaluation-service-review-batch009-v1-20261117/README.md).

## Interpretation

Separate physical task failure, normal program return, horizon exhaustion and service interruption. Successful tool execution does not establish physical success; service failure does not establish an inferior control policy. The complete aggregate retains all attempts and reports infrastructure failures separately. The five cases here are descriptive evidence within the still-incomplete formal matrix.
