# Corrected worker wiring for motion segmentation transparency

This new frozen version retains the complete 48-case schedule and every
segmentation/parity requirement of [v1](recovery-interruptible-motion-preflight-v1.md).
The only execution change is importing `pyrualean.hosts.surrol_native` directly
in the worker before installing its instance-local robot factory. The original
worker incorrectly accessed `native.host`, although the native executor imports
that module inside its execution function. This caused startup failures before
simulation. The v1 implementation, raw attempts and accounting remain unchanged.

The segmentation algorithm and trace-coalescing auditor are reused byte-for-byte
from v1. A separate worker module and runner preserve the old frozen hashes.
The new worker-wiring test invokes the complete worker setup with the actual
installed host module and a mock native execution, verifies segmentation is
installed, and checks factory restoration. This supplements the six motion and
coalescing tests; it is not native episode evidence.

Reserve 48 new native attempts, zero model calls, no automatic retries. These
are an explicitly corrected protocol version, not replacement outcomes in the
v1 ledger. The six source programs, two development seeds, four conditions,
fixed regrasp applications and native 50-step horizon are unchanged. No
interrupt decisions are enabled. Require all 48 physical-action, outcome,
state, aggregate-return and cost comparisons to pass before admission.

Publish the prepared manifest before running
`scripts/run_interruptible_motion_preflight_v2.py`. The run and full audit use
separate immutable output paths. Report v1 failed-attempt costs separately from
this version; unknown costs remain unknown, even when startup logs indicate the
failure occurred before simulation. A failed preflight cannot establish recovery
efficacy or justify a learned-method benchmark.
