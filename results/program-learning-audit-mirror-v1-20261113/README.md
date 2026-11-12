# Read-only audit replay on a local WSL filesystem

The second attempt reproduced the published V4 continual-learning **first
prefix audit exactly as a parsed JSON object**, using byte-identical source
files and experiment artifacts. This is an operational reproducibility check,
not another learning experiment or evidence of policy improvement.

| Attempt | Input files | Input bytes | Copy and verification | Audit duration | Result |
|---|---:|---:|---:|---:|---|
| 001 | 3,697 | 401,612,197 | 75.438 s | 0.888 s | Rejected: missing root requirements file |
| 002 | 3,698 | 401,614,067 | 65.181 s | 134.514 s | Exact reference audit match |

The first builder selected nested implementation hashes only when a filename
contained `/`. That incorrectly excluded `requirements-local-20261107.txt`.
Attempt 002 corrected file selection and used a fresh directory. All 3,697
shared input hashes were unchanged, and the requirements file was the only
additional input. The failed attempt is retained below.

The second audit reconstructs the already published first checkpoint, not the
later four-checkpoint snapshot. Source and copied inputs were checked again
after execution. No model request or simulator rollout was issued; active
experiment processes and their automatic finalizers were not modified.

The timed copy phase excludes input discovery and dependency enumeration.
These are single-run measurements with uncontrolled filesystem caches and
concurrent experiments. They do not establish a controlled speedup ratio,
cold-cache performance, or a guarantee for full-study audits.

## Evidence

- [Machine-readable verification and artifact hashes](verification.json).
- [Reference published prefix audit](../skill-group-continual-v4-20261113/learning-prefix-audit-001.json).
- Attempt 001: [input hashes](attempt-001-inputs.json), [result](attempt-001-result.json),
  [rejected audit](attempt-001-audit.json), [exact builder source](attempt-001-builder.py.txt).
- Attempt 002: [input hashes](attempt-002-inputs.json), [result](attempt-002-result.json),
  [reconstructed audit](attempt-002-audit.json), [exact builder source](attempt-002-builder.py.txt).

## Repeating the check

Use the pinned native Python environment described in
[local setup](../../docs/local-setup-20261107.md). Create a new, empty directory on
the local WSL filesystem. From `attempt-002-inputs.json`, copy each path in
`file_sha256` from the repository to the same relative location in that new
directory, verifying each file against its listed SHA-256. Include the pinned
third-party sources and assets; copying only Git-tracked project files is not
sufficient. Keep the source tree untouched.

From the copied directory, run the original auditor with the native environment:

```bash
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  scripts/audit_skill_group_continual_v4_prefix.py \
  runs/skill-group-continual-v4-20261113 \
  --out _mirror/prefix-audit.json
```

Require exit code zero, exact parsed-JSON equality with the copied reference
audit, and unchanged SHA-256 for every copied input after execution. Preserve
any failed attempt and use another new directory for a corrected replay.
The archived builders show the actual historical executions; they use local
paths and a private selection index, so the explicit archived input map above
is the portable definition of this replay.

Future final audits require their own complete, immutable input maps and
provenance checks. This one-prefix validation does not by itself authorize
substituting a partial mirror for a full-study audit.
