# Continual V4 analysis entry-point correction

The [complete audit](calibration-closure-audit-001.json) passed. The original finalizer then selected the generic continual analyzer, which rejects the V4 manifest schema. The [original traceback](analysis-dispatch-failure-001.log) is preserved.

The V4-specific analyzer successfully produced the [final analysis](calibration-closure-analysis-002.md) from that same complete audit. No model requests or simulator attempts were repeated, and no study inputs, outcomes or costs were changed. The [binding record](analysis-dispatch-amendment-001.json) records both outputs and the original error.

To regenerate the analysis into a new output path from the repository root:

```sh
python scripts/analyze_skill_group_continual_v4.py runs/skill-group-continual-v4-20261113 --audit results/skill-group-continual-v4-20261113/calibration-closure-audit-001.json --out /tmp/continual-v4-analysis.json
```

This analysis-dispatch error is separate from the earlier interrupted audit, which did not produce a completed report. Neither event is a new simulator or model failure.
