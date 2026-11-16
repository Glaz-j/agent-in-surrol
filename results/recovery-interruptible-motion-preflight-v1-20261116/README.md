# Closed: startup wiring failure, no interface admission

The full 48-slot run and accounting audit have completed. All 48 attempts failed
before entering the native executor: the worker accessed `native.host`, but the
executor imports `host` locally inside its execution function. There are no
successful native episode records and no parity result. The six isolated unit
tests did not cover worker setup; a dedicated wiring test is added in v2.

The sealed ledger retains all 48 invalid attempts, zero model calls, and **48
unknown-cost attempts**. Summed known steps/queries are zero; this is not a claim
that unknown costs were measured as zero. All process logs show the same startup
exception. There were no automatic retries or edits to the frozen v1 runtime.

[Full failed-run audit](final-audit.json) ·
[Corrected v2 protocol](../../docs/recovery-interruptible-motion-preflight-v2.md)

## Original freeze record

# Angle-free motion segmentation: frozen 48-case transparency preflight

The complete paired schedule and implementation are frozen before execution.
All six original programs retain their fixed regrasp code, both development
scene seeds and all four conditions. Budget: 48 native attempts, zero model
requests, zero automatic retries. This is interface qualification, not recovery
efficacy or a learned-method benchmark.

Angle-free single-arm moves are split into at most two-step chunks; explicit
rotation and simultaneous-arm calls remain intact. Aggregate Move returns retain
the original start, cap and total physical steps. No public State queries are
added in this disabled-interruption mode. Six focused tests pass in Windows;
validation in the pinned native environment and the full native audit are
reported separately below when completed.

Admission requires equality of every physical action, initial/final state,
outcome, physical/query cost and coalesced public trace on all 48 cases. Raw
primitive counts and wall time may differ. No results exist at this freeze.

[Protocol](../../docs/recovery-interruptible-motion-preflight-v1.md) ·
[Manifest](../../runs/recovery-interruptible-motion-preflight-v1-20261116/manifest.json) ·
[Paired reference](../recovery-failure-distribution-v1-20261116/README.md)
