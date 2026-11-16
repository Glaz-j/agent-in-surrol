# Complete feedback preparation for the broader recovery cohort

This adds an input builder for subsequent synthesis, not a new recovery method
or a model request. It cannot consume partial distribution outputs: require
the complete sealed primary audit, exact manifest/terminal/auditor hashes and
all bound raw evidence. Keep all 48 cases and 192 planned controller slots.
Unsupported and invalid slots retain their dispositions and costs, without
inventing physical efficacy labels for them.

For valid trajectories, retain every physical primitive and every paid public
state query. Reuse the existing grasp-relative trajectory encoder, adding the
recorded full tip Euler angles, object yaw, achieved-goal geometry, world scale,
query observations and explicit within-call grasp displacement. This improves
the input's explicit pose coverage; it does not establish that the old
representation lost translation or that representation caused prior failures.
Commands retain the arguments actually recorded by the existing encoder; no
missing target orientation or within-call contact history is fabricated.

The model payload includes all six source programs and the unchanged fixed
endpoint/regrasp bodies, complete outcomes and explicit controller roles.
Per-step evaluator success, task/seed identity and the host's fault schedule
are excluded from normalized state features. Complete-episode success remains
the training outcome. Host-only case provenance stays outside `model_payload`;
future requests must serialize only `model_payload`, not the full host artifact.
Case indices are linkage identifiers, not runtime policy inputs.

Exact repeated state rows and complete trajectories share references. No
example is selected away, numeric value rounded, failed case discarded or
trace truncated. A canonical-hash round trip must reconstruct every case.
Lossless refers to this explicitly normalized feedback representation, not
reconstruction of omitted evaluator fields or absolute world translations.
Both encoding and decoding preserve input immutability even when caller objects
share references. Test single/dual-arm states, recorded queries, invalid and
unsupported slots, pose preservation and exclusion of evaluator identity.

The closed 24-attempt contact-refresh cohort provides a native integration
check without new execution. Its primary audit and every raw hash are verified
before encoding. Report the resulting exact byte counts and round-trip hashes.
This is not validation on the still-running 184-attempt distribution screen.

After the distribution audit completes:

```
python scripts/prepare_recovery_distribution_feedback.py --out results/recovery-failure-distribution-v1-20261116/complete-feedback.json
```

The builder reports actual compact JSON byte sizes; it makes no unverified
claim about model context limits or tokenizer counts. Before any later model
request, inspect the full failure catalogue, freeze its synthesis protocol and
resource ceilings, and check that the complete request fits the actual model
interface. A size failure must not silently truncate feedback or drop cases.
No search-budget extension, new model call or benchmark admission follows
automatically from successful feedback preparation.
