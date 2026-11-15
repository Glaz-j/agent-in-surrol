# First executable binding-policy synthesis and no-outcome control

Generate four candidate policies through **two** independent Astra requests,
two candidates per request. Keep the existing `gpt-6-astra`, high reasoning,
8192-token output limit and local proxy transport. Each request has a 300-second
timeout and exactly one HTTP attempt, without automatic retries or output repair.
This stage generates and validates code; it allocates **zero native rollouts**.

The requests share the same system contract and the same ten canonical input
states. `matched` additionally receives audited paired continuation outcomes;
`unfed` receives no outcome feedback. Neither receives original variable names,
task/seed labels, source coordinates or final evaluation outcomes. The unfed
condition still receives selected development inputs, so it is a no-outcome
control, not a no-experience or no-context baseline. This is one request per
condition, not evidence of independent-search stability.

The ten input states come from the frozen online none/partial/full comparison.
All three branches share the reached state before their first eligible update.
The branches change only the listed bindings, then continue the source program
with simple physical recovery and no later binding edits. Outcomes and costs
belong to those exact branches; coordinate-only edits have no assigned outcome.
The two no-trigger scenes have no counterfactual edit labels and are recorded
as such. Later full-episode evaluation must retain all scheduled scenes.

Before calling the model, require the complete native binding-interface
preflight, freeze every request byte, and publish the manifest. Validate all
returned bodies against the pure-code contract, supplied inputs, exhausted
budgets and native candidate compilation for all three development sources.
Rejected or failed calls consume their slot and retain raw responses and costs.
Do not rewrite a candidate to make it compile. Keep both candidates from every
accepted call, including candidates whose decisions match a fixed comparator.

The audit rechecks request/response hashes, provider-reported model/usage,
validation, budget settlements, provenance of each training label, and compiled
programs. Model routing metadata does not establish provider engine attestation.
Reuse of the 48-run development study and 24 interface/correction attempts is disclosed; these
costs and earlier discovery costs are additional to the new generation tokens.

## Subsequent evaluation

Passing this stage establishes only executable candidate generation. It cannot
admit a learned method, claim improved recovery, or prove transfer. Freeze a
small native candidate screen next; include no edit, fixed selective/full/open-
jaw updates, the fixed coordinate-only rule, and simple physical recovery, with equal access and budget. Use
replacement checks to establish whether generated edits add behavior.

New source generation and disjoint source/scene evaluation need their own
frozen manifests. Retain unsupported code and generation failures in coverage.
Require benefit over the strongest fixed comparator or a meaningful cost saving
before expanding to the ten-task by ten-scene normal benchmark and a second
environment. Existing independent-search controls continue separately; this
two-request synthesis comparison does not replace them.
