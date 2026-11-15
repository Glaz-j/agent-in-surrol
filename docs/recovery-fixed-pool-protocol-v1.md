# Common-bank acquisition diagnostic v1

This experiment separates selection of physical tests from model generation.
Its programs and condition design are fixed before collecting outcomes. It is
an acquisition diagnostic, not a new recovery algorithm or an independent
generation-search repetition.

## Paid bank

Use the common initial candidate plus **all eight** candidates submitted in the
two rounds of the historical A and random-search branches. Retain every candidate;
do not filter by historical success. Pin source files and executable fingerprints.
The same three historical training-source programs provide NeedlePick,
PegTransfer and BiPegTransfer, with their native 50-step horizons.

For each source, include the three historical warm condition designs (clean,
strong attenuation and mixed translation/attenuation). Select nine further
conditions by deterministic farthest-point coverage of the existing five design
features, breaking ties by condition identifier. Outcomes do not enter selection.
These are condition-design parameters, not features exposed to robot code.

Use new scene seed **1703** for all conditions. The explicit-seed inventory checks
existing root manifests; tasks and source programs remain historically exposed.
The bank is development evidence and is not a fresh final-test benchmark.

Each candidate/source/condition is executed twice from the same initial state:
with monitoring disabled, and with fixed checking. Both arms use that candidate's
action edits and layout. Thus the control is the same candidate without its
intervention policy, not the unmodified original source program.

Nine candidates × three sources × twelve conditions × two policies gives
**648 paid native episodes**, with **zero model calls**. Use two workers and a
180-second episode watchdog. Invalid attempts retain their slots and remain in
coverage. No retry, simulator rollback or episode reset inside execution is added.

Before execution, require complete audited historical ablations, original/full
physical parity with the old study, and reproduced original 160/220 and full
210/220. Freeze a separate admission record binding that audit. Publish both
manifest and admission record before collecting the bank. Preparation alone
does not authorize bypassing this scientific gate.

## Acquisition replay

Run the unchanged historical acquisition function on the common paid bank.
For each candidate/source, reveal the three warm pairs first, then permit exactly
three new condition queries. The adaptive rule only receives design features and
already revealed labels. Random acquisition uses seeds 27101, 27102 and 27103,
with the existing 100 × source-index offset and per-round increment. The same
seed schedule is shared across candidates. Adaptive ties are deterministic;
repeat it once, not three times disguised as independent runs.

The historical score is retained: it weights episode-level silent failures,
harmful interventions, responded failures and interventions not required for
completion. It is a counterexample-discovery heuristic, not a probability or
held-out success metric. Report known scores, unknown labels, silent failures,
harmful cases and exposed resource scores; no future labels enter acquisition.

Use the native trace auditor to check scenario pairing, candidate compilation,
runtime decisions, raw evidence hashes, action counts and cost settlements.
Derive labels only after these checks. Record every decision, its history hash,
rankings and revealed labels so the query sequence can be independently replayed.

## Cost and inference boundaries

Count **all 648 episodes** once as bank creation cost, including observations a
particular replay never reveals. Replay-exposed paired costs are a separate
diagnostic; they do not erase unused collection cost. Model generation of the
historical candidate pool is shared historical expenditure, not free discovery.
Summed episode times are not elapsed wall-clock duration of parallel collection.

There is one scene seed per source. The three random replays reuse the same
physical outcomes; report their individual scores and descriptive mean/spread/
worst result without treating them as independent model searches or new scenes.
No significance claim is based on those three correlated replays.

The next generation-feedback study still requires three independent complete
searches, conditionally ten, with matched-feedback, no-feedback resampling,
static-guidance and mismatched-feedback controls under shared budget ceilings.
Its protocol, model requests and final test split must be frozen separately.
