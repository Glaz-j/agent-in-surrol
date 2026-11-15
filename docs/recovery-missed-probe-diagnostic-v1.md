# Omitted-checkpoint diagnostic

This is a post-hoc mechanism experiment on already exposed development scenes.
It does not modify the frozen historical ablation, fixed-pool diagnostic or
independent-search protocol, and is not a new held-out benchmark.

The historical `bounded_completion_release_first` candidate has three warm
development cases where its fixed-check policy succeeds and its no-intervention
policy fails. In all three, its first positive-step repair occurs at a checkpoint
omitted by the historical two-point probe selector. Retained non-model probe
samples for this candidate contain no final-success changes. This motivates a
specific test of whether selection missed beneficial individual interventions.

Before execution, publish a manifest that binds the old audited study, the
unchanged compiled candidate, both historical trajectories, all selected sites,
this protocol and the diagnostic implementation. Select **all three** warm
fixed-policy gains; do not choose a favorable subset. Require the no-intervention
and fixed trajectories to have identical physical prefixes up to the first
positive-step fixed repair and verify that its checkpoint was omitted.

Run one new episode for each case. Start from the same initial scene and execute
the same compiled source. At the omitted checkpoint, choose `check`: obtain the
normal public observation, evaluate the existing monitor and invoke its existing
repair if it fires. Continue at every other checkpoint, including later ones.
The existing 50-step native horizon includes recovery and continuation. There is
no within-episode reset, automatic retry, new code generation or model request.
The separate budget is three native attempts and zero model calls; previous
controls keep their historical provenance and cost reference.

The report audits actual dispatch, perturbation actions, receipts and costs using
the existing native execution auditor. It verifies initial pairing, exact
pre-intervention physical prefixes, the chosen checkpoint and action, and complete
continuation outcomes. Retain invalid executions and excluded samples. Success
under a single intervention supports the claim that the old sampling missed a
positive training label on that case. Failure leaves multi-intervention or other
history dependence unresolved. Neither outcome establishes transfer, a population
success rate, or novelty for the proposed joint synthesis algorithm.
