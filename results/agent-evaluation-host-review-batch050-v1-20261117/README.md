# B1 startup interruption: batch 050

The original `B1_ActiveTrack_s871009_codeact_high_r0` attempt stops at host
startup with `AttributeError`, before task-card creation, scene fingerprints,
transport construction or model requests. It takes 0 environment steps and
submits 0 model requests. Its process lasts 6.7318 seconds and exits with code 2.
There is no final native-state observation: the native verdict is **unknown**.
The host result's default `success=false` is not an observed robot-task failure.

The stop receipt retains five preceding completed attempts and the startup
failure. No attempted case is replaced. The next unattempted index is 1506;
continuation uses the existing infrastructure-acknowledgement mechanism after
the compatibility review and committed source amendment.

## Diagnosis and validation

The parent B1 helper unconditionally reads `backend._envelopes`, a cache retained
by PSM backends. ECM backends construct envelopes from live state and lack this
attribute. The failed record's stack points to that read; a separate non-model
check reproduces it in all sixteen ECM task/seed/wording combinations.

The correction handles an absent optional cache while applying the same frozen
wording. Forty development-only checks (ten tasks, two known seeds, two wording
variants) pass. Scene, observation, image and target-trajectory fingerprints
remain identical with zero environment steps. All five method prompts remain
byte-identical to the parent PSM implementation in its twenty-four checks.
No model request or extra formal test scene is used for validation.

The [registered source amendment](../agent-evaluation-formal-v1-20261117/amendments/README.md)
retains the original protocol and exact before/after source bundle. Original
cases, schedule, budgets, native interface and agent mechanisms are preserved.
Per-case receipts record the new source version only for previously unattempted
indices from 1506. The outcome index separately preserves unknown native verdicts
from boot failures. The complete source/amendment/accounting test selection has
34 passing tests.

## Evidence

- [Machine-readable review](review.json): original result, process and dispatch hashes, zero-request accounting and the amendment identity.
- [Original evidence](evidence.tar.gz): the parent protocol, complete startup-failure directory, dispatch claim and terminal stop receipt.

This archive reviews the interruption; batch 050's full cross-configuration
audit and release follow completion of its remaining cases. This failure stays
in all-attempt accounting and is classified as host infrastructure, with an
unknown native verdict. It must not be attributed to CodeAct's control policy.
