# Batch 019: execution-outcome review

The complete batch has 30 audited episodes, 26 native successes and four native failures. This review covers all four failures and binds their annotations to the sealed evidence archive. It preserves the original trials and frozen protocol. The first three cases below are BiPegTransfer, seed 871005.

## CodeAct: distinct execution sequences across requested effort levels

| Requested effort | Observed repetition and state transition | Subsequent execution | Final native outcome |
|---|---|---|---|
| high | Request 004 contains identical receiver-handoff blocks, executed as cells 007/008. The first handoff establishes receiver holding at step 29; the repeated open-jaw hover loses it at step 30. | A fresh recovery approaches at step 41, closes at 43 and lifts at 45, without establishing holding. | Unsuccessful at step 45, five steps remaining. |
| low | Request 004 also contains identical receiver-handoff blocks. The first establishes receiver holding at step 29; the second refreshes state, then loses holding during its open-jaw hover at step 31. | A fresh recovery reaches the grasp position at step 42, closes at 44 and lifts at 47, without establishing holding. | Unsuccessful at step 47, three steps remaining. |
| medium | Request 002 contains identical pickup blocks, executed as cells 003/004. The first establishes donor holding at step 18; the second opens the donor at step 19, then reacquires holding at step 33. | Donor positioning finishes at step 36. Two identical receiver-handoff blocks from request 004 end at steps 41 and 45 without establishing receiver holding in the recorded post-primitive states. | Unsuccessful at step 45, five steps remaining. |

All three cases finish before the environment horizon, with adapter finish status `unknown` and native success false. The high and low cases each have nine successful Python tool returns plus finish; medium has eight plus finish. All tool turns return normally, with no provider or host failure. Reported model usage is complete: high has six requests and 84,174 total tokens; low has six and 82,534; medium has five and 67,156.

The low-effort recovery approach reports positional `reached=true` but `angle_reached=false`, with angle error 0.051424909702751265. The subsequent closure and lift do not establish holding. This association does not establish that the angular residual caused failure.

The medium-effort narrative states that five remaining steps are insufficient for recovery and delivery. That is the agent's assessment, not an independently verified impossibility result. The high/low traces must not be used to describe medium as losing an already established receiver grasp: its recorded receiver holding remains false throughout.

Other repeated blocks have different effects. Initial state queries consume no physical steps; low's query blocks are textually different despite querying the same states. Repeated donor positioning in all three cases uses zero additional steps once the target is reached. Medium's donor-positioning blocks are textually different. These are distinguished from the repeated side-effecting pickup and handoff programs.

The evidence establishes duplication in client-visible responses, the corresponding executed cells, and the observed state transitions. It does not resolve upstream model generation versus proxy message assembly. No deduplicated counterfactual or replacement trial was run, so successful completion without duplication is not established.

## PegTransfer, seed 871004, CodeAct-high

The first hover reaches its target at step 10; a repeated hover uses zero extra steps. Request 002 then contains two textually different, AST-equivalent descent/closure/lift programs, executed as cells 003/004. The first establishes holding after the lift at step 32. The second reopens the gripper while descending to the retained grasp target, loses holding, and ends that descent at step 43 with reached=false. Closure ends at 47 without holding; the subsequent lift reaches the 50-step horizon before its target, still without holding. No delivery or placement release is executed.

The repeated descent and final lift have Cartesian residuals 0.011287569709231034 and 0.10409754606224281, respectively, in environment coordinates. Four Python tool turns and finish return normally. Three client requests report 35,854 total tokens with complete usage and no provider/host failure. This case exhausts the horizon, unlike the three BiPegTransfer cases above.

Formatting differs between the paired blocks, so byte identity is not claimed. AST equivalence confirms matching program structure, while the trace supplies the physical state transitions. Client-visible repetition does not establish its upstream source or guarantee that removing it would complete the task.

Exact source hashes and locators are retained in [cause-review.json](cause-review.json). Complete failed-case coverage and source bindings were validated against [audit.json](audit.json) and the sealed archive. Provenance validation does not establish counterfactual causation.
