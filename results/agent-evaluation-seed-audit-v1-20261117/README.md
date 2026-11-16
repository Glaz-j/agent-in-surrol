# Candidate formal-scene seed exposure audit

Candidate interval: **871000 through 871009**, inclusive, for the ten native tasks.
This read-only audit did not instantiate scenes or call a model.

`scripts/audit_confirmation_seed_exposure.py --start 871000 --stop 871010 --include-ignored` inspected **128,079** retained metadata JSON files under `runs/` and `results/`, including ignored and hidden paths. It found **zero matching structured seed values and zero parse/read errors**. The exact auditor hash and repository HEAD are recorded in `audit.json`.

The compressed evidence contains the complete report, including every inspected relative path and content digest. `audit.json` is its compact public summary, with hashes for the full report, inventory and archive. The files themselves are historical project artifacts; this archive does not duplicate their contents.

A supplementary current-tree search of Python, Markdown, TOML, YAML and JSON under `repro/`, `scripts/`, `docs/` and README for the numeric bands 870000–871999, 880000 and underscore-form equivalents found only a substring inside an unrelated SHA-256 digest. It found no scene seed or command in the candidate band. This supplements, but does not replace, the [historical source/range audit](../../docs/seed-provenance-audit-20261107.md), which identified earlier implicit development ranges.

## Scope

- A metadata seed can refer to a non-scene RNG; positive matches require interpretation. There were none in this interval.
- Absence from the retained inventory is not proof about deleted files, other machines, unretained commands or arbitrary implicit ranges.
- Concurrent development used known seed 0; attenuation calibration is registered for known seeds 0 and 1. Neither uses this candidate interval.
- The candidate was selected before viewing its scenes or scores. This report does not itself launch the formal evaluation or claim that the 100 physical initial states have already been verified distinct.
- One redundant read-only audit process was stopped while the original audit completed. No model or robot execution was involved; the completed report is retained unchanged in the archive.

Scene geometry, initial observations and the complete ActiveTrack target trajectory will be fingerprinted in each formal episode. These fingerprints establish pairing across methods and panels independently of merely sharing an integer seed.
