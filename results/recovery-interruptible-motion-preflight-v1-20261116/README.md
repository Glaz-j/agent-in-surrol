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
