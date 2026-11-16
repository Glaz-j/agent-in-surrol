# Complete feedback codec checked on 24 closed native trajectories

Three focused tests pass. The [native round-trip check](round-trip.json)
verifies the completed contact-refresh audit and every bound raw artifact,
then reconstructs all 24 normalized trajectories exactly after packing.

- Expanded recorded poses retain roll, pitch, yaw and achieved-goal geometry.
- Every physical motion and paid state query is included for valid runs.
- Repeated states and trajectories share references: **730,890 to 122,049 bytes**,
  with 91 unique normalized states and 11 unique trajectories.
- Failed outcomes, unsupported/invalid dispositions and input immutability are
  covered; the latter dispositions are exercised by unit tests.
- No new native execution or model call was made.

These bytes describe the defined normalized feedback, not an invertible copy
of every raw log field. They are not a token count or a verified model-context
admission. This closed-cohort check is separate from the running 184-attempt
distribution screen. Its complete feedback builder requires that screen's
finished audit before using outcomes. See the [input contract](../../docs/recovery-distribution-feedback-v1.md).

Reproduce the native check with a new output path:

```
python scripts/prepare_recovery_distribution_feedback.py --check-closed-cohort --out /path/to/new-round-trip.json
```
