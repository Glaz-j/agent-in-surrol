# ECM instruction-cache compatibility amendment

This source amendment follows the [retained B1 startup interruption](../../agent-evaluation-host-review-batch050-v1-20261117/README.md).
The parent [protocol](../protocol.json) stays byte-for-byte unchanged. Its 2,700
cases, initial seeds, ordering, budgets, task information, agent mechanisms and
no-replacement rule are preserved. The 1,500-episode B0 release is unchanged.

## Change and boundary

The parent B1 helper expects a PSM envelope cache that ECM does not retain.
The sole environment-facing correction treats that cache as optional while
applying the same preregistered instruction. PSM cached instructions continue
to be updated. No action, observation field, prompt strategy, retry policy or
reasoning setting is tuned from test outcomes.

The first **1,506 attempted cases, indices 0--1505, retain their original source
version and receipts**. This includes the startup failure at index 1505. The
source amendment applies only to unattempted cases from **index 1506**. Each
new case gets `source-amendment.json`, bound to its registered case and this
manifest; its process receipt binds the same amendment identity. The worker
checks the binding before opening the environment or model transport.
Historical cases cannot be relabeled or repeated through the amended worker.

The remaining source changes implement the closed source-delta validator,
per-case/run receipts and evidence mirroring. The native interface and all
agent-runtime source hashes remain identical to the parent. The validator
rejects any source change outside the registered set. Support changes package
the amended evidence and preserve unknown native verdicts from boot failures.

## Evidence and checks

- [Manifest](ecm-language-cache-v1.json): exact parent, effective boundary, before/after source hashes and all artifact hashes.
- [Source bundle](ecm-language-cache-v1-sources.tar.gz): complete before/after files and supporting scripts/tests.
- [Non-model validation](ecm-language-cache-v1-validation.json): all forty task/seed/wording checks.
- [Validation evidence](ecm-language-cache-v1-validation-evidence.tar.gz): original cards, physical/observation/trajectory snapshots and image bytes for independent comparison.

The validation covers ten tasks, development seeds 0 and 1, and both frozen
wording variants, with **zero model requests and zero environment steps**.
All sixteen ECM checks reproduce the parent error; all forty corrected checks
pass with unchanged scene, observation, image and trajectory fingerprints.
The twenty-four PSM checks also preserve every method's prompt byte-for-byte.

The selected 34 tests pass, including independent reconstruction of all forty
physical fingerprints, a closed source set, a rejected altered artifact,
a rejected shifted boundary, immutable mirrors, unchanged legacy attempts,
unknown boot verdicts and infrastructure continuation without replacement.
A separate indexer regression rebuilds the published 1,500-episode index:
only the indexer-source identity changes; all outcomes and review bindings
are identical. A non-model worker fixture accepts the exact next-case receipt
and rejects a forged receipt before execution.

## Reproduction and continuation

Extract the source bundle into a fresh directory, then use the pinned WSL
Python environment to repeat the development-only parity check:

```bash
python scripts/check_agent_evaluation_language.py \
  --legacy-language EXTRACTED/before/repro/agent_evaluation_panels/language.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --out NEW_DEVELOPMENT_VALIDATION
```

The registered sources and tests must be committed and pushed before dispatch.
The amendment manifest and evidence are mirrored into the run root and carried
inside subsequent batch archives. Historical B0 artifacts remain auditable
without the amendment because it was not applied to their cases.

The reviewed continuation command is:

```bash
python scripts/run_with_local_proxy.py repro.agent_evaluation_campaign.runner \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --out runs/agent-evaluation-formal-v1-20261117 \
  --batch-index 50 --acknowledge-infrastructure-stop
```

This acknowledgement resumes only the existing dispatcher receipt's unattempted
indices. It does not replace the failed startup attempt. After batch 050 is
complete and audited, the normal sequence resumes at batch 051. Registration
was performed once at the recorded stop boundary; the sealed manifest is not
regenerated from later test outcomes.
