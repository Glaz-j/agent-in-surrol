# Successor-aware contact checkpoints

This is an evidence-driven development iteration, not a new independent test.
Both known strong-attenuation BiPegTransfer failures are recovered by the simple
flag monitor with short blocks (2/2, four local continuations total), while short
progress monitoring, speed alone and speed plus progress remain at 0/2. The
matched ten-episode diagnostic retains all failures. The initial failed descent
is followed by a gripper close; progress toward that descent is insufficient to
establish the next operation's precondition.

## Two explicit factors

1. Guarded segmentation: preserve original Python statement order and original
   cell boundaries; group noncontact work as before, but place checkpoints both
   before and after contact operations (gripper changes, paired-arm moves, or
   closed-gripper moves). Compound statements remain atomic. There is no hidden
   simulator access, new waypoint, or change to the original motion parameters.
2. Successor-aware monitoring: keep the old public-state progress heuristic,
   but recognize an immediately upcoming unconditional, literal gripper close.
   If the preceding open-gripper approach on that arm is unfinished, require a
   bounded continuation before dispatching the close. Use the identical retry
   helper, five-step per-intervention cap, two reserved steps and maximum two
   interventions. Do not infer arbitrary Python branch semantics or claim a
   formal precondition proof.

This is a hand-designed rule motivated by exposed traces, not a learned value
function or optimal scheduler. No language-model calls are added. An online
cost-aware scheduler and matched model budgets remain separate requirements.

## Gates and comparisons

Three unit tests cover literal versus conditional close recognition, terminal
success precedence, and exact statement order with contact boundaries. Before
measuring outcomes, three native P0 seed-0 clean runs must reproduce the frozen
efficiency executor's actions and final states exactly under guarded splitting.

This three-case gate passes. The first audit report is retained as a failed
checker attempt: it compared scenario version hashes across the mild and stress
packages, whose clean physical settings are identical but version labels differ.
The final checker requires identical clean physical-specification fields, initial
scene/observation hashes, full action sequences, final states and frozen base
dependencies. No simulation was rerun or altered to repair that checker issue.

Then run a six-case diagnostic: two exposed BiPeg strong-attenuation scenes,
each with flags, progress and successor-aware monitoring under guarded blocks.
After that gate, use the complete 24-scene stress development bank for:

* Guarded blocks with flags, progress, successor-aware, and speed plus
  successor-aware policies (96 episodes).
* Successor-aware monitoring with the previous adaptive blocks (24 episodes),
  to separate monitor changes from additional checkpoints.
* Simple flags with short blocks (24 episodes), the necessary strong baseline.

Together with the completed progress/adaptive arm, these support A/B/A+B for
checkpoint placement and successor awareness. The speed combination is a second
exploratory factor, not a preselected final algorithm. All extra synthesis and
simulation costs, duplicate diagnostic scenes and negative outcomes remain in
the ledger. Freeze independent confirmation only after selecting the mechanism.

The six-episode diagnostic is complete and independently audited: guarded flags
and guarded successor-aware monitoring each recover 2/2 cases in 40 and 41 steps,
with two continuations per case. Guarded progress alone recovers 0/2. Thus this
pilot shows the new rule retains the simple flag baseline's recovery ability;
it does not show an advantage over that baseline. The full three-part matrix
has started and will test whether successor awareness also avoids unnecessary
interventions in the other scenes.
