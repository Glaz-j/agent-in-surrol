# Matched online-repair documentation probes

The completed [audited results](../results/monitor-api-contract-pilot-v1-20261113/summary.md)
are 6/12 successes without intervention, 7/12 with the abbreviated prompt and
11/12 with the native reference. All 36 executions and 24 model requests are
accounted for; the native treatment uses 1.93 times as many tokens. Its one
rejected proposal belongs to a successful PegTransfer episode; its only task
failure is a separate BiPegTransfer episode with a valid repair proposal.

This diagnostic asks whether supplying the native API reference changes the
validity, physical outcome and cost of model-generated repairs. It follows the
[native transport parity check](../results/monitor-api-contract-preflight-v1-20261113/summary.md).
The treatment replaces the entire abbreviated API section with documentation
rendered by PyRUA from the native robot class, including argument ranges and units.
It therefore measures an API-documentation change, rather than the isolated effect
of one motion-bound sentence.

The [frozen protocol](../runs/monitor-api-contract-pilot-v1-20261113/manifest.json)
uses the historical `early_grip_sparse` joint candidate and three historical PSM
source programs. Seeds 1500 and 1501 are crossed with strong and mixed perturbations,
giving 12 scenes. The saved inventory checks that neither seed is listed in the
case fields of earlier root manifests. These are new initializations of familiar
tasks, not unseen task families or a new A/B/stack/joint experiment.

Each scene first receives a full paid control execution with no intervention.
The existing public-checkpoint rule selects one eligible point: at least six
remaining steps, empty-held indication before unmet target, then earliest index.
All selections are written before the first model probe. Both prompt treatments
then reexecute the complete program and request one repair at that same point.
The auditor compares their actual physical prefixes and public request contexts;
only system documentation and recorded native elapsed times may differ before
generation. No physics snapshot restoration or free prefix execution is used.

The hard limits are **36 native executions and 24 model requests**. Within each
scene, the two treatments run sequentially; their order alternates across scenes.
Both retain Astra/high/8192 request settings, the existing 75-second request
timeout and native episode budget. If no eligible checkpoint exists, both arms
continue without a model request and remain in the 12-scene denominator. Rejected
proposals, provider failures, generated-code exceptions and unsuccessful tasks
retain their paid slots. There is no automatic retry, argument clamping or manual
repair of generated code.

The report separates task completion, regressions against the control, invalid
executions, invalid proposals, provider errors, exceptions inside generated
repairs, step-bound violations, token usage, model wait, simulator steps and public
queries. Missing evidence and unknown token costs remain explicit. Historical
candidate learning and source-generation costs are inherited inputs; this small
diagnostic reports its additional costs and does not replace the larger studies'
cost accounting.

The [runner](../scripts/run_monitor_api_contract_pilot.py) and
[auditor](../scripts/report_monitor_api_contract_pilot.py) are pinned before
execution. A successful result would justify a separate corrected calibration and
evaluation; it would not establish the performance of the learned allocator or a
new research contribution by itself.
