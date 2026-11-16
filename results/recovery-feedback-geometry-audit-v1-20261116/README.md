# Historical feedback already preserves stationary-goal translation

The [complete audit](report.json) rejects the proposed explanation that the old
feedback representation discarded translational drift in these cohorts.
It verifies the actual matched request submitted in the corrected refinement
round, losslessly unpacks it, and matches every supplied trajectory to its
audited native execution. Twelve rejected candidate entries remain rejections.

| Evidence | Trajectories | Arm/action intervals | Moving goals | Intervals with grasp drift at least 1 mm |
|---|---:|---:|---:|---:|
| Actually submitted feedback | 30 | 257 | 0 | 75 |
| Complete latest controller study, reencoded by the old encoder | 64 | 514 | 0 | 164 |

With a stationary goal, subtracting the before/after goal-relative-to-grasp
vectors reconstructs grasp displacement. Adding the change in tip/object
relative-to-grasp position reconstructs their world translations, in metres.
The maximum reconstruction error is below 1.4e-17 m in both cohorts.
Goal stationarity is checked against raw states, not assumed from the encoding.

This does not reconstruct orientation, prove general observability, establish
that the model performed this inference, or exclude an effect of presentation
on learning. The latest 64 executions were reencoded for this analysis; they
were not supplied in that historical model request. No new native/model calls.

Three tests cover independently moving objects/tips, a moving-goal
counterexample, and malformed or changed feedback. Reproduce with
`python -m unittest tests.test_recovery_feedback_geometry` and
`python scripts/audit_recovery_feedback_geometry.py --out NEW_REPORT_PATH`
in the pinned compatible environment; the report binds code and source hashes.

Decision: do not launch another synthesis round justified by missing
translation. Investigate the physical failure of the fixed regrasp and retain
the independent-search stability study before admitting any learned method.
