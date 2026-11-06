# Native Codex/MCP SurRoL — attempt 01

One previously seen development scene: NeedleReach seed 0. The real backend
reported success after 9 steps: 3 Responses requests, 1 native outer turn,
1 Python cell, 1 finish, 2 state queries and 2 moves. This is an integration
preflight, not a full benchmark or the original paper experiment.

See the [result and limitations](../../../../docs/native-codex-surrol-preflight-result-20261107.md)
and the original [private-audit report](report.json).

Run `python verify_public.py` from this directory (or pass its path from elsewhere).
Only Python's standard library is required. It reads the archive and makes no
network/model/simulator calls. It checks public evidence; it does **not** rerun
all 773 checks of the original private audit.

- `evidence/guard`: three exact original request/response/record groups.
- `evidence/episode`: original prompt, card, code, MCP events and backend ledger.
- `evidence/run`, `evidence/windows-owner`: original identity, supervision and cleanup records.
- `evidence/configuration/config.final.toml`: original configuration after CLI exit.
- `derived/config.startup.derived.toml`: reconstructed startup configuration, bound to the recorded startup hash.
- `derived/bridge-comparison.json`: private bridge hashes and allowlisted comparison results; the bridge raw bytes are not included.
- `derived/resource-summary.json`: sampled resource summary; full samples remain private.
- `source`: exact key source snapshots; `audit_private.py` depends on private originals and is not the portable verifier.
- `provenance`: exact-copy map, original contract, packaging scope and known-local-credential scan record.
- `index.json`: SHA-256 and byte lengths for every other package file, including the verifier itself.

Model IDs and 49,775 tokens are provider-reported. Cached input is included in
input; reported reasoning output is included in output. No dollar cost is
inferred. The backend predicate, not the `finish` prose or move `reached` flag,
determines success. Configuration trust append, automatic system-skill/context
injection, the observer's unlocalized `FileNotFoundError` and final stop code 5
are preserved and explained in the result document.

No credential value or credential hash is included. Do not mistake private-file
paths or hashes in the audit report for public availability of those files.
