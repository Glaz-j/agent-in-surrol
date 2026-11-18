# Frozen runtime source and asset capsule

This read-only capsule preserves the exact bytes of **286 runtime/scenario
source and asset files** pinned by the original formal protocol, plus the
registered compatibility amendment and its support sources. Applying the
eleven-file overlay gives the **293-file amended closure** used from registered
case index 1506 onward. Earlier attempts retain the original source version.
No policy, prompt, scoring function, environment parameter or result changes.

The capsule contains 303 regular files in a 14,890,708-byte compressed archive:

- `base/`: all 286 original source/asset files, each checked against its frozen
  protocol hash. The four superseded originals are recovered from the already
  published amendment evidence; unchanged files are read from their verified
  local originals.
- `overlay/`: the five registered changed/new sources and six support sources,
  checked against the published amendment's hashes.
- `metadata/`: byte-preserved protocol and amendment JSON.
- `licenses/`: the SurRoL and PyRUA-Lean license texts from the pinned checkouts.
- `reproduction/`: the compatibility requirements and upstream setup script.

[manifest.json](manifest.json) records every member's size and SHA-256, the
archive identity, both source counts and the verifier identity.
[verification.json](verification.json) records the actual positive verification
and four rejected negative controls. [sources.tar.gz](sources.tar.gz) is the
source payload; no model requests or simulator runs are needed to inspect it.

## Verify without executing the captured code

Clone with `core.autocrlf=false` so the public verifier and JSON artifacts keep
their committed bytes. From the repository root:

```bash
python results/agent-evaluation-source-capsule-v1-20261118/verify.py
```

The standard-library verifier checks the complete archive member set, safe
relative regular-file names, sizes and hashes, then independently checks the
base files against the original protocol and the overlay against the registered
amendment. It reads the archive in memory and does not extract into or modify
the running checkout. If copied elsewhere, supply `--protocol`, `--amendment`
and `--capsule` explicitly.

The negative controls reject changed archive bytes; a changed base source even
after updating its outer manifest/hash; a missing registered overlay; and a
path-traversal member. These checks verify source provenance and coverage, not
a new performance replication or a fresh dependency installation.

## Byte identity and execution location

The original experiment includes both Windows CRLF source files and Linux LF
installed copies. For example, the native-host template and its installed copy
have identical normalized text, but different byte hashes. This capsule retains
both originals; text normalization is not applied to their source pins.

The installed plugin also captures `REPO_ROOT` as
`/mnt/e/so101/project_trials/pyrua-surrol`. The locator's recorded bytes are
part of source identity. An execution reconstruction must account for this
import path; retaining the original location through an isolated mount is one
option. Regenerating the locator for another location creates a new byte-level
source identity. This source-only check does not establish execution portability
at an alternative path.
Do not overwrite an active checkout or resume the published original run as a
new replication. Historical execution requires its corresponding source
revision, dependency environment, service configuration and a separate output
directory; the capsule alone does not assert these conditions are reproduced.

See the [installation and validation record](../../docs/local-setup-20261107.md),
[frozen protocol](../agent-evaluation-formal-v1-20261117/README.md) and
[source amendment](../agent-evaluation-formal-v1-20261117/amendments/README.md).
Rebuilding published analyses and paper figures from the evidence does not need
this historical execution location, model access or simulator execution.
