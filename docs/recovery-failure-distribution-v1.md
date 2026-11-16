# Fixed recovery failure distribution on new development scenes

Freeze before any execution. This is a development inventory for subsequent
recovery synthesis, not an expansion of the rejected contact-refresh candidates
and not final or independent-search confirmation.

## Question and population

Which failures remain after strong fixed recovery, and does choosing among the
fixed controllers have any whole-controller completion headroom? Use all six
unchanged source-100/101 programs (NeedlePick, PegTransfer, BiPegTransfer) on
both scene seeds 52000 and 52001. The same seeds cross both program sources.
These are 12 program/scene pairs but only six task/scene clusters, not twelve
independent physical scenes. A pre-freeze scan of 155 top-level run manifests
and split files found neither seed token; docs/scripts also had no occurrence.
This bounded check is not a claim of exhaustive global seed provenance.

Each pair has four conditions: clean, and a three-step jaw-open command override
starting at native action index 14, 22 or 30. Use arm 0 for single-arm tasks and
arm 1 for BiPegTransfer. Retain late or ineffective overrides, already-open
jaws, early task termination, clean failures and all errors. This is a declared
actuator-command fault, not a claim to model natural slip. Do not change goals,
teleport objects, alter grasp constraints or expose the schedule to controllers.

## Frozen controllers and denominators

1. Original program.
2. Direct fixed endpoint recovery, unchanged from the six-source preflight.
3. Direct fixed 0.5 mm contact-tolerance regrasp, unchanged from that preflight.
4. Existing fixed xy binding update plus the same fixed regrasp body.

The direct-attachment preflight must pass compilation and complete disabled
replay parity on all six sources. Preserve source ASTs, original motion
arguments, native 50-step horizons, two-invocation limits, six-step endpoint
and fourteen-step regrasp caps. Direct apps are byte-equivalent JSON objects
copied from the frozen preflight, including their original provenance.

For xy, retain the old compilation rejection of source-101 BiPegTransfer.
Do not silently substitute the direct controller. Consequently there are
**192 planned slots, 184 native attempts, eight unsupported slots and zero
model calls**. Each arm has 48 cases: twelve clean and 36 faulty. Common support
across all four arms has 40 cases, ten clean and thirty faulty. Unsupported
slots stay in full denominators and are not simulator failures. Pin the old
inventory and application bytes, reconstruct the new body replacement, and
publish the manifest before running. No retries or adaptive case selection.

## Audit and decision

Reconstruct every application; verify the complete native ledger, receipts,
dispatch, action transformations, public-query counts, runtime errors, initial
scene/observation pairing, and clean/fault physical prefixes. Record actual
override windows, changed commands and holding losses separately. Compare all
controllers' outcomes and costs, including failures; efficiency comparisons
use only paired successes. Count all repairs and verify their physical call
intervals, holding gains/losses, remaining budgets and xy binding decisions.

Report the complete 48-case denominator for each arm, the 40-case common
support comparison, and the full-coverage direct-controller comparison. Unknown
or invalid outcomes cannot become demonstrated physical failures or wins.
Compute the hindsight union of successful fixed controllers minus the best
single fixed controller only on fully valid common cases. This is an analytical
headroom measure, not a deployable learned selector or local causal label.
Separate fully covered failures from failures whose xy comparator is unsupported.

Keep every clean and faulty execution available to synthesis. Future synthesis
should target recurring, observable physical failures beyond fixed controls;
it must later be tested on matched interventions and fresh validation scenes.
Do not learn local treatment effects from diverged whole-controller trajectories.
Do not infer that a scheduled fault caused a failure when the clean case already
fails, and do not treat code variants, timing variants or repeated seeds as
independent search repetitions. No new learned method is admitted by this screen.

Run: `python scripts/run_recovery_failure_distribution.py --out
runs/recovery-failure-distribution-v1-20261116 --prepare` (then publish),
`--run`, and finally `--audit
results/recovery-failure-distribution-v1-20261116/final-audit.json`.
