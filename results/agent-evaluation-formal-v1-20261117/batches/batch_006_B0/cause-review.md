# Batch 006: descriptive review of both unsuccessful episodes

This complete batch contains 30 attempts: all 15 StaticTrack configurations
succeed; 13 of 15 PegTransfer configurations succeed. These are two scene
instances, not a full task or method ranking. Both failures are retained.

The machine-readable [review](cause-review.json) binds the observations below
to the sealed result hashes and exact evidence locations in
[the batch archive](archive.json). The validator checks provenance and complete
failed-case coverage; it does not establish counterfactual causation.

## CaP-low: transport incomplete at normal program return

`B0_PegTransfer_s871000_cap_low_r0` establishes a grasp during lift at step 34.
Its generated policy reserves six environment steps for release and assigns
ten to transport. That transport reaches its local step limit with
`reached=false` and a residual distance of 0.0522683 simulator coordinate units.
The release branch requires `reached=true`, so it is not entered. The program
returns at step 44, still holding the object, with six steps remaining and
native success false. There is no tool exception or provider failure.

This is an incomplete physical task at program return, not exhaustion of the
full environment horizon. No alternate speed, local step limit, or release
policy was tested; changing one parameter is not established as a sufficient
repair.

## CodeAct-high: duplicate blocks in received service output

`B0_PegTransfer_s871000_codeact_high_r0` receives two similar approach blocks in
its first response and two byte-identical descend-close-lift blocks in its
second response. The raw `response.body` contents exactly match the assistant
transcript. The four extracted blocks exactly match workspace cells 001–004
in execution order. The local adapter therefore executes the received blocks
once each; it does not duplicate one received block during parsing.

The first approach consumes ten environment steps and the second consumes
zero. The first grasp-and-lift sequence establishes holding at step 32. The
repeated sequence begins with an open-gripper descent, after which holding is
false at step 42. Its close and lift consume the remaining eight steps.
The episode ends at the 50-step horizon without native success. All four
Python executions return without tool exceptions, and all three model
requests return without a reported provider failure.

The duplicate is established at the service-response boundary. These logs do
not identify whether model generation or an upstream proxy transformation
introduced it. No deduplication or replay experiment was performed, and the
formal runtime and this trial have not been changed.

## Interpretation

These cases expose different execution failures: returning before physical
completion, and consuming the horizon after repeated received actions.
Neither a normal protocol return nor successful Python execution proves task
completion. They are descriptive cases within a still-incomplete evaluation;
they do not establish an overall ordering of methods or reasoning efforts.
