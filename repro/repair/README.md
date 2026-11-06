# Candidate executor, before optimization

This package represents and executes **new** development candidates and provides
an independently auditable single-attempt generation component. It does not yet
select tests or run a repair search, and it claims no measured improvement.
The original P0 baseline stays in its unchanged `repro.offline` bundle as the
complete assistant response sequence. A candidate is a separate artifact; its
`parent_policy_sha256` names either the complete task policy object in that bundle
or a complete, hash-verified ancestor candidate. An explicit `--ancestors` JSON
list supplies all candidate ancestors in direct-parent-first order. Every link
must match its hash, task and source bundle, with no repeats, and terminate at
the exact original P0 policy object. Missing or extra links are rejected. The
saved lineage proves identity only; a future suite must separately verify that
any required parent passed its development acceptance gate.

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

Every attempt is immutable and records candidate/response/source/implementation
hashes, initial scene/observation/images/trajectory hashes, native messages/events,
tool turns, primitive ledger, zero-cost dispatch journal and backend verdict.
Implementation identity includes every new repair Python/Markdown file and the
complete identity of its unchanged offline/evaluator/environment dependencies.
An optional `--expected-implementation` file binds an independent episode process
to the identity frozen by a future suite; a mismatch is rejected before output.

The CLI defaults to validation only. `--run` is an explicit execution mode, but
**a future suite must run every episode in a separate process with an external
watchdog**: the native deadline does not interrupt arbitrary Python computation.
No repair suite or complete search protocol is implemented here. Do not run real
candidates until their generation, selection, budgets and evaluation plan have
been independently frozen.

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
The caller still needs a hard process deadline around network generation: an
HTTP operation timeout is not an absolute overall deadline. A future scheduler
must bind ancestry, source/evaluator identities, branch budgets and acceptance
gates; this component alone does not prove an RSI implementation or result.
