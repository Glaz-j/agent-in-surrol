# Frozen ten-task scoring contract

This read-only review documents what a confirmed completion means in the
registered evaluation. It adds **zero model calls and zero environment runs**,
and changes no scoring, agent, prompt, schedule, denominator or earlier result.
The [contract](contract.json) binds all ten task descriptions to 15 source files
already pinned by the [formal protocol](../agent-evaluation-formal-v1-20261117/protocol.json).
Source-function locations and excerpt hashes make the manual reading inspectable.

| Task | Scored quantity | Frozen completion condition |
|---|---|---|
| NeedleReach | Tool-tip position | Euclidean goal error < 0.025 simulator units |
| NeedlePick | Needle waypoint, link 1 | Euclidean goal error < 0.025 simulator units |
| GauzeRetrieve | Gauze base, link -1 | Euclidean goal error < 0.025 simulator units |
| NeedleRegrasp | Needle waypoint, link 4 | Euclidean goal error < 0.025 simulator units |
| PegTransfer | Block base | XY error < 0.025 **and** absolute height error < 0.020 simulator units |
| BiPegTransfer | Block base | XY error < 0.025 **and** absolute height error < 0.020 simulator units |
| ECMReach | Camera position | Euclidean goal error < 0.005 simulator units |
| MisOrient | Computed misorientation angle | Absolute angular error < 0.01 radians |
| StaticTrack | Normalized image centroid | Centroid error < 0.01 |
| ActiveTrack | Target-in-view survival | Reach the 500-step horizon without upstream out-of-view termination |

The six manipulation tasks use `SCALING=5`; the table reports the corresponding
raw simulator thresholds. The four camera tasks use scaling 1. All tasks have
50-step horizons except ActiveTrack. These numerical units should not be
presented as unscaled physical distances. The strict inequalities above are
the source predicates, rather than the local motion primitive's tolerance.

Nine tasks use a latched upstream `is_success` event. **ActiveTrack is the
exception**: its upstream array observation has no native success event, and
upstream termination signals loss of view. The frozen adapter counts survival
to the complete horizon as a pass. That rule does not itself impose a tighter
centering-error, camera-roll or mean-reward threshold. The legacy result field
`native_success` includes this disclosed adapter verdict; a cross-task result
should be called benchmark completion rather than ten native success events.

The frozen StaticTrack source includes an additional orientation expression
that subtracts the achieved angle from itself. For finite values it is zero,
so its conjunction does not enforce roll correction. This review reports the
implemented criterion rather than silently substituting a desired-angle term.
MisOrient is a separate task and does score its computed angular error.

The manipulation endpoint predicates do not separately validate a grasp,
release or donor-to-receiver handoff sequence. In particular, NeedleRegrasp
and BiPegTransfer completion cannot alone establish procedural handoff
adherence. The [five-endpoint BiPegTransfer review](../agent-evaluation-native-predicate-review-v1-20261118/README.md)
shows the distinction on sealed paired evidence. No new procedural requirement
is imposed retrospectively. Program return, motion-target convergence, holding
state, benchmark completion and procedural adherence are distinct observations.

## Verification

From the repository root, with the frozen upstream checkout available:

```bash
python results/agent-evaluation-score-contract-v1-20261118/verify.py
```

The standard-library-only verifier checks the exact protocol file and semantic
identity, frozen full-source hashes, source-function ranges and excerpt hashes,
ten-task coverage, horizons, and the native-event versus adapter-survival split.
It imports no simulator or model client. It verifies provenance and coverage;
the prose interpretation remains a manual source review. The
[verification receipt](verification.json) binds the contract and verifier and
records rejected negative controls. This is documentation of the existing
benchmark, not a new intervention, an explanation of individual failures, or
an estimate of how much any scoring term affects success rates.
