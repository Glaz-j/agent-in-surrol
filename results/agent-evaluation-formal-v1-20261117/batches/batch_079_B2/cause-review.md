# Batch 079: complete trace-linked failure review

This attenuation batch contains 30 attempts: **27 confirmed benchmark completions and three unsuccessful physical executions**. No host/provider interruption or unknown usage occurs. All three failures are incomplete normal returns, with steps remaining and no global-horizon truncation.

The [validated review JSON](cause-review.json) has SHA256
`4768e83b83039e2edcaddd27583df4c5d19bad2246800f4ede29f257dfbe602b`. See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz). This is partial B2 coverage, not a complete-panel ranking.

| Configuration | Steps | Remaining | Recorded ending |
|---|---:|---:|---|
| BiPegTransfer 871007, CaP high | 44 | 6 | Receiver acquired block; local delivery misses; release branch skipped; still holding |
| BiPegTransfer 871007, Native PyRUA high | 49 | 1 | Receiver acquired block; delivery reaches; released endpoint remains unsuccessful; model finishes |
| NeedlePick 871007, CaP high | 13 | 37 | Initial hover misses position; guard returns before first grasp attempt |

Both BiPegTransfer failures establish source holding and subsequent receiver holding after donor release. They are not failed handoffs inferred from a pre-release closure flag. CaP reserves six steps for release, but its local delivery does not reach; the release guard skips opening and the policy returns with receiver holding. Native online PyRUA reaches its local delivery target and opens for six steps, but the native predicate remains false and it finishes with one step left. The model's explanation about displacement and insufficient recovery time is kept separate from the observed endpoint; no settling extension or placement correction was tested.

Direct tools, ReAct and CodeAct succeed on this same BiPegTransfer scene. On NeedlePick 871007, all other four methods succeed while CaP returns at its first hover guard despite a two-attempt loop being present. No descent, closure or lift executes in that CaP attempt.

These separately generated policies do not isolate causal effects of motion budgets, release guards or placement heights. All attempts retain the registered source-amendment receipts. No controller change, extra delivery correction, extended motion/settling, horizon extension or replacement was run. Unused steps alone do not establish recoverability, and local motion convergence is distinct from native completion.

## B2_BiPegTransfer_s871007_cap_high_r0

The initial paired open-jaw approach reaches both position targets and requested yaws at step 12. Donor arm 1 descends to the source at step 15 and closes through step 18, still unheld at that sampled endpoint. Its closed-jaw lift reaches at step 23 with donor holding=true. Twelve attenuation-window commands are exposed and changed. Carry to the handoff line reaches at step 30 with donor holding retained.

Receiver arm 0 hover reaches at step 30 without advancing environment steps, contact descent reaches at step 33, and closure through step 36 leaves donor holding and receiver unheld. Donor opening through step 37 briefly leaves both arms unheld. A one-step open-jaw donor clearance reaches at step 38 with receiver holding=true and donor unheld, establishing acquisition by the receiving arm after source pickup. The pre-release receiver closure flag alone would misclassify this handoff.

The receiver then attempts closed-jaw delivery at its current carrying height, reserving six steps for release. The six-step delivery ends at step 44 with reached=false and final_dist=0.006415915537982543 under position tolerance 0.001. Receiver holding remains true. The branch at lines 163-166 executes release only when delivery reports reached; it instead prints Delivery incomplete and ends without releasing the receiver.

The single Python policy turn and finish return normally, without an execution error. Native success is false at step 44 with six steps remaining, goal_dist=0.13011, receiver holding=true and no truncation. One policy-generation request reports 12,708 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after successful source pickup and receiver acquisition but unsuccessful local delivery, not failed handoff or global horizon exhaustion.

ReAct succeeds on the same initial scene. Separately generated policies do not isolate the effects of motion limits or the release guard. No modified policy, extra delivery correction, extended local motion, horizon extension or replacement was run; reserved unused release steps alone do not establish successful recoverability or placement.

## B2_BiPegTransfer_s871007_pyrua_high_r0

The initial paired approach ends at step 8 with both positions not reached and both requested yaws reached. A subsequent paired descent ends at step 13 with receiver position reached and donor position not reached; donor closure through step 16 remains unheld at that sampled endpoint. Closed-jaw donor lift reaches at step 21 with donor holding=true, followed by reached carry at step 28 retaining holding. Twelve attenuation-window commands are exposed and changed.

Receiver contact descent reaches at step 30, and receiver closure through step 33 leaves only donor holding. Donor opening at step 34 leaves both arms unheld. Paired receiver lift and donor clearance reach both targets at step 36 with receiver arm 0 holding=true and donor arm 1 unheld, establishing receiver acquisition. This is not an unsuccessful handoff inferred from the pre-release closure flag.

Receiver delivery to the place-point XY at fixed carrying height reaches at step 43 with receiver holding=true. Six opening steps end at step 49 with both arms unheld and native success=false. The agent then returns a failure finish with one step remaining; no further placement correction executes. Final goal_dist is 0.11905 and no truncation occurs. Successful local transport and release do not establish native task completion.

All nine Python turns and finish return normally. Ten online requests report 134,695 tokens with complete usage and no provider interruption. This is an incomplete online normal return after source pickup, receiver acquisition, reached delivery and unsuccessful released endpoint, not horizon exhaustion. The finish attributes failure to displacement on release and calls one remaining step insufficient; those are model explanations, not a counterfactual physical or feasibility test. No modified policy, extra correction, extended settling or horizon extension was run.

## B2_NeedlePick_s871007_cap_high_r0

The only physical primitive is the initial open-jaw hover, capped at thirteen environment steps. It ends at step 13 with position reached=false (final_dist=0.017398868412110604) while requested yaw is reached; holding remains false. Twelve attenuation-window commands are exposed and changed.

The policy contains a two-attempt pickup loop, but the first-hover guard at lines 45-47 returns before descent, closure or lift, rather than proceeding to another attempt. Later transport/feedback branches exist but are not executed. Normal output reports Hover not reached.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 37 steps remaining, goal_dist=0.22283 and no truncation. One policy-generation request reports 11,514 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return before source pickup, distinct from the same batch BiPegTransfer failures after successful receiver acquisition.

No modified policy, extended first approach, horizon extension or replacement was run. Unused steps alone do not establish recoverability, and a single local motion limit does not establish scene infeasibility.
