# One compiled recovery candidate from two audited Astra requests

The [final audit](final-audit.json) accounts for both requests: **46,384 tokens,
two HTTP attempts, zero native rollouts**, with no retry or manual response edit.
Matched feedback produced an accepted two-candidate submission (37,492 tokens);
the no-outcome submission was rejected by validation (8,892 tokens). Of the
matched candidates, candidate 0 was rejected on all applications for accessing
`jaws_blocked`, which is not a public Move field. Candidate 1 compiled unchanged
against all three sources under both generated and fixed predicates: six
applications. Compilation establishes interface acceptance, not recovery success.

The [prospective native screen](../../docs/recovery-grasp-synthesis-screen-v1.md)
retains all 48 planned slots: 12 eligible executions and 36 unsupported slots.
No-outcome rejection in a single request does not establish feedback superiority;
that comparison still needs independent repetitions and matched budget controls.

The [rejection diagnostic](rejection-diagnostic.json) further separates two
interface failures. The unfed submission was rejected because one identifier
has 44 characters, beyond the frozen 40-character limit. This is not evidence
of ineffective recovery behavior. The matched candidate reuses `command` for
Move and Gripper returns across loop stages. A fixed minimal reproducer confirms
that the conservative checker rejects a stage-correlated Gripper access that
executes correctly with typed stubs. This demonstrates a checker coverage
limitation, not full-candidate validity. Original responses and rejection labels
remain unchanged; neither diagnostic admits or executes the rejected candidates.

Two Astra requests are frozen in the [generation manifest](../../runs/recovery-grasp-synthesis-v1-20261116-002/manifest.json).
Each requests two body/predicate pairs. Matched feedback contains all six audited
development cases and three controller trajectories per case; unfed receives
the same source code, baseline, API and limits without execution outcomes.
Both use Astra/high/8192 and no retries. Native generation cost is zero.

The prompt shares repeated states and trajectories without changing numbers or
removing cases. A round-trip decoder checks exact reconstruction before freezing
the request. Request sizes are 84,552 and 11,894 bytes; costs are not assumed
equal. An earlier staging directory exceeded the 128,000-byte request limit
before any request, claim or manifest was created. It remains local preparation
evidence; the `-002` manifest is the executable generation plan.

Every returned body is compiled against all three source programs with generated
and fixed applicability. Rejected submissions and compilations remain visible.
The prospective full screen has up to 48 native attempts, including all clean
and fault cases. A model response or native compile is not recovery efficacy.

[Protocol and admission scope](../../docs/recovery-grasp-synthesis-v1.md) ·
[Hand-written comparator evidence](../recovery-grasp-repair-pilot-v2-20261116/README.md).
