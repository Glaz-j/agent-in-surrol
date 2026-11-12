# Balanced normal coverage extension

The user requested ten tasks times ten initial scenes as the uniform main
benchmark, with perturbations as a separate layer. The
[supplemental protocol](normal-extension-protocol-v1.md), validated entry point,
analysis and complete 700-case manifest were published at `2069d4ec2` before
the first additional episode.

## Coverage

| Component | Existing | Added | Final normal coverage |
|---|---:|---:|---:|
| Source 0, each offline arm | 100 | 0 | 100 |
| Source 1, each offline arm | 30 | 70 | 100 |
| Source 2, each offline arm | 30 | 70 | 100 |
| Native online shared reference | 100 | 0 | 100 |

Five offline arms are retained, so the extension adds 700 physical attempts.
The balanced comparison will contain 1,500 offline attempts plus 100 unique
native-online attempts. Original stress results remain separate. This is a
post-analysis coverage extension, not a newly blinded test: the same scenes
were already evaluated for source zero. The algorithms and original protocol
remain unchanged.

## Current checkpoint

The dispatcher is running. [Checkpoint 01](../results/normal-extension-v1-20261112/checkpoint01-audit.json)
audits 28 completed original attempts, with no semantic audit errors or provider
calls. This is a partial coverage snapshot, not a final score or method ranking.
The remaining slots are still being executed. The published paper and its
1,584-attempt analysis continue to describe the completed earlier experiment.

Eight entry-point/matrix/runtime checks passed before dispatch. New episodes
invoke the unchanged original runtime through the separately frozen extension
entry point. The original 1,584-case manifest still passes its coverage test.

## Final analysis after all attempts are terminal

```bash
python scripts/report_normal_extension.py runs/normal-extension-v1-20261112 --out results/normal-extension-v1-20261112/final-audit.json
python scripts/compare_normal_extension.py runs/normal-extension-v1-20261112 --audit results/normal-extension-v1-20261112/final-audit.json --out results/normal-extension-v1-20261112/balanced-normal-final.json --markdown results/normal-extension-v1-20261112/report.md
```

The comparison rejects incomplete coverage, verifies all original and added
result hashes and matched initial states, and requires exactly ten tasks times
ten scenes for every source/arm. It reports per-task completion, supplemental
paired tests, conditional PSM efficiency, and the additional physical resources.
All output paths are exclusive: use fresh paths for rechecks. No new model calls
are requested by the extension or its reporting tools.
