# First feedback-conditioned recovery-code refinement

The initial body pilot generated two new behaviors, collected each exact body's
unconditional intervention effects, and fitted applicability trees. This next
stage tests whether those execution effects can inform a subsequent code
revision. It is one refinement round, not a complete independent-search study
or evidence that a revised body improves robot performance.

## Frozen two-arm generation comparison

Issue one Astra request per arm, serially in matched/no-new-feedback order.
Each requests exactly two new recovery bodies. Both arms receive identical
initial code libraries, fixed source programs, public API, constraints and
prior candidate identifiers. Only the matched arm receives the full pilot's
development feedback: all reachable sites, valid and invalid trials, complete
suffix outcomes, costs, intervention events, and exact-body applicability
models. Neither receives calibration or screening outcomes, nor the other
arm's new response. The initial library already has historical feedback in its
ancestry; "no new feedback" does not mean a model with no prior execution
knowledge. Known input lengths differ and must be reported.

Use the existing model routing and request contract: high reasoning effort,
8,192 output-token ceiling, maximum 128,000 request bytes, one HTTP attempt per
arm, 300-second timeout, no retries and no output edits. All failed or rejected
calls remain charged. Reject reused identifiers and initial-library duplicates
under comment/format-insensitive Python AST comparison. Identical behavior
between the two new arms is allowed and reported, not silently filtered.
AST difference is not a claim of semantic novelty.

Compile each valid submitted body against all three development parents using
an unconditional fresh-state guard, with base actions, layout, source suffix,
50-step horizon and maximum two recovery invocations unchanged. Compilation
failure remains visible. This stage performs zero native robot rollouts.

## Evidence and accounting

Preparation requires the completed joint pilot's full reconstructed audit and
raw donor data to be published together. It verifies the exact bytes of every
donor file, the audit, declared inputs and repository-owned implementation against
one immutable published Git commit. Installed PyRUA and SurRoL dependencies are
checked byte-for-byte against their hashes in that same published pilot manifest;
they are not required or claimed to be vendored in this repository. Only the two
explicit dependency roots qualify, and their complete checked digest inventory
is retained in the host receipt, outside model prompts. A missing, added or changed donor file
prevents export. The complete native audit is not rerun for identical published
bytes; the original reconstruction entry point remains available to reviewers.
Raw donor data always require exact bytes. Repository Python/documentation
sources may have Git's CRLF/LF checkout difference only; each such case records
both digests, and the working source must still match the original frozen
execution digest exactly. No experiment source is rewritten to normalize it.
The exporter enforces training-only feedback and body/label/model bindings.
The prompt encoder retains all evidence without numerical rounding or
favorable-row selection. Record an immutable inventory of all terminal donor
files before and after export, excluding only the lock marker. Later execution
and reporting require that exact inventory, the audit and all frozen source
dependencies to remain unchanged. This avoids repeated expensive full native
replay while preserving the audited snapshot used to create the prompts.

Publish the frozen requests, lineage and protocol before either call. Audit
actual sent bytes, provider responses, validation outcomes, both calls' token
costs, and all parent compilations. Keep initial code-generation and pilot
discovery costs separate from these two new calls. Equal call/output ceilings
do not imply equal realized token costs. A valid generation audit does not
imply useful code or a successful algorithm.

## Following physical evaluation

Every changed body requires new native labels; none inherits its predecessor's
effect labels. The next physical study will freeze a ten-initial-seed training
design, the same training budget for both new arms, and fresh calibration and
cross-program screening scenes before executing any revised body. Compare
simple recovery, the fixed library, the initial generated library, and each
refined library using the same context-supported selector. Retain all failed
proposals and compilations in the method outcome and cost accounting.

The primary questions are whether new bodies recover failures the fixed
library cannot solve, whether joint behavior/applicability updates transfer,
and whether matched feedback improves results or discovery cost over the
no-new-feedback arm. The separate three-repeat independent-search study and
the eventual fresh ten-task by ten-scene final benchmark remain outstanding.
