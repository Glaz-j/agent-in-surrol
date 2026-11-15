# Qualify a bounded gripper command fault before recovery research

This is an interface qualification, not an algorithm experiment. Use the three
unchanged source-100 programs (NeedlePick, PegTransfer and BiPegTransfer) at their
generation scene 4100, where the published native replay qualified all three as
successful. This provides a successful clean counterpart; scene 1804 would
confound induced failures with already failing original executions. The scene
is development data, not a final test.

Run each program once without the fault and once with it: six native attempts,
zero model calls, zero automatic retries. Before launch, freeze the source
programs, prior replay proof, implementation and complete six-case schedule.
Retain every outcome, including no observed effect or invalid execution.

The host overrides only the selected gripper action component to +1 (open)
at physical action clocks 22, 23 and 24, within the unchanged 50-step native
horizon. The selected arm is 0 for single-arm tasks and donor arm 1 for
BiPegTransfer. The window is the same across tasks and was specified before
examining fault outcomes; it is not triggered by hidden holding state. It may
occur when a gripper is already open or after a task has terminated. Both are
recorded as limited exposure, not converted to grasp failures. Native joint,
contact and release mechanics handle the requested command. No object
teleportation, direct constraint edits, task-goal edits or extra steps are used.
The policy receives ordinary observations and never receives the fault schedule.
This models bounded actuator command failure, not naturally occurring slip.

Qualification requires complete attempt/receipt/cost accounting; unchanged
original responses; all requested/applied action pairs exactly matching the
declared transformation; complete window-event coverage; immutable goals in
each observed fault step; and identical initial states and action prefixes
between clean and fault runs. Each disabled-fault clean run must exactly match
its published replay's full action sequence, semantic primitive ledger, final
state, task success, physical steps and public query count. The requested action
at the first fault step must also match the clean run if both reach that step.
Post-fault changes in later requested actions are allowed as actual closed-loop
responses, not treated as additional host interventions.

Report requested/applied jaw values, changed-command count, holding transitions,
clean/fault successes and physical steps. An observed holding loss is counted
only when the selected arm transitions from holding to not holding in the same
fault step. Fault qualification does not require such a transition, but learning
a regrasp policy is motivated only by actual evidence of lost holding or a
relevant execution failure. A clean parity failure blocks using this interface
for algorithm comparisons. No recovery benefit is inferred from qualification.
