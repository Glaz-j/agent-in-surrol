# Development program repair

This package represents and executes **new** development candidates, selects
development tests, and runs a bounded search with independently audited evidence.
Implementation and synthetic validation alone imply no measured improvement.
The original P0 baseline stays in its unchanged `repro.offline` bundle as the
complete assistant response sequence. A candidate is a separate artifact; its
`parent_policy_sha256` names either the complete task policy object in that bundle
or a complete, hash-verified ancestor candidate. An explicit `--ancestors` JSON
list supplies all candidate ancestors in direct-parent-first order. Every link
must match its hash, task and source bundle, with no repeats, and terminate at
the exact original P0 policy object. Missing or extra links are rejected. The
saved lineage proves identity only; the suite separately records whether any
required parent passed its development acceptance gate.

Each candidate cell becomes exactly one native `python` tool call, followed by
one final `finish`. The unchanged native `run_openai_agent`, `ArmToolkit` and
offline `RecordedTransport` dispatch that sequence. The transport never contacts
a model, and the new prompt is ignored by that transport. Only Python code can
condition on live public robot observations. A finish claim never overrides the
backend's success predicate. Source generation costs remain in the source bundle;
candidate generation costs are unknown to this executor, not assumed zero.

Execution is limited to integer development seeds 0–39, the source's unchanged
native task horizon and feedback/image conditions, and 120 seconds of offline
wall budget. ActiveTrack pins the host trajectory seed and saves its complete
hash. Seed 0 must match all original initial-state fingerprints. Host diagnostics
remain outside the candidate workspace and are never policy input.

Compilation, all native `audit_source` flags and extra AST restrictions are
checked before any output or simulator boot. The checks prohibit private/host
access, file IO, nonwhitelisted imports, reset, and reading case identifiers;
they are conservative checks, **not** a complete security boundary. Native
permitted numerical modules and public robot/state APIs remain available.

`repair-static-v2` tracks lexical scopes and ordered assignments instead of
sharing one variable-name map across unrelated helpers. It conservatively joins
possible branches and follows helper parameters, defaults, returns and closures.
Its unsupported syntax and finite analysis limits are supplied in every method's
common model-visible static contract. The frozen implementation records the
checker version; the independent auditor binds validation to that version.
The technically stopped development-v2 run retains its original checker and
cost evidence in Git; development-v3 starts fresh from P0 under a new manifest.
See `docs/repair-development-protocol-v3.md` for the changed compatibility limits
and the rule against reusing stopped-run candidates.

Every attempt is immutable and records candidate/response/source/implementation
hashes, initial scene/observation/images/trajectory hashes, native messages/events,
tool turns, primitive ledger, zero-cost dispatch journal and backend verdict.
Implementation identity includes every new repair Python/Markdown file and the
complete identity of its unchanged offline/evaluator/environment dependencies.
An optional `--expected-implementation` file binds an independent episode process
to the identity frozen by the suite; a mismatch is rejected before output.

The episode CLI defaults to validation only. The production suite runs every
new episode in a separate process with a 150-second external watchdog around
the native 120-second budget. The native deadline alone does not interrupt
arbitrary Python computation. A frozen campaign is required before dispatch.

`generation.py` accepts an already frozen request body and host provenance. Its
CLI also defaults to validation; `--run` permits exactly one HTTP attempt with
zero retries. It requires the exact `gpt-6-astra`/high/8192 submission contract,
at most 128000 UTF-8 request bytes, and at most 16 MiB response bytes. These byte
limits are not token counts. Provider-reported input, cached input, output,
reasoning and total tokens are retained independently of candidate validity;
missing optional details and unavailable costs stay unknown. A wrong model or
invalid required usage prevents candidate acceptance. The component never fixes
model code or JSON, and only the host supplies source/parent identities.

The exact request/response bodies and hashes are archived unless known
credentials or unsupported content encoding prevent safe inspection. Headers
are allowlisted; exceptions retain their type only. Oversized responses stop
the transport and retain an incomplete-prefix hash, not a truncated candidate.
The suite imposes a 930-second external deadline around generation. An HTTP
operation timeout alone is not an absolute overall deadline.

`production.py` defaults to preparing an immutable plan. It independently
reaudits the original 120 episodes and the three predeclared failure repeats,
binds the public-feedback source bytes, freezes test-selection permutations and
API documentation, and records the full implementation/environment identity.
`--run` uses the existing plan. Only the model-generation child receives the
selected API credential. The suite never replaces an interrupted or unknown
attempt with a retry.

The first protocol has three tasks, five methods, two generation rounds per
method and a final development comparison. See the [frozen-plan protocol](../../docs/repair-development-protocol-v2.md).
The original bank, candidate selection and final comparison all use known
development seeds 0–39. None is an untouched test set. Raw per-attempt evidence
must be independently audited before reporting improvement.
