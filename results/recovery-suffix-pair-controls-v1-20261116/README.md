# Closed compilation preflight: original-source restriction

The [complete compilation closeout](compile-closeout.json) retains 32 planned
controller applications. Twenty compile; twelve instrumented inline programs
are rejected with `this compiler requires original PSM code`. The original
compiler intentionally requires an original source artifact, whereas each
audited inline program is correctly recorded as a candidate descendant.

No robot episode or model call was launched. The 64-slot plan has 40 eligible
slots, but running that subset would not supply the intended paired recovery
comparison. This manifest is closed and must not be resumed. Its prepared
programs and exact rejection records remain unchanged.

The [v2 adapter](../../repro/recovery_suffix_control_compiler/adapter.py) admits
only the exact four parity-audited descendants, preserves their real ancestry,
and leaves native program/API checks and the runtime unchanged. Three tests
check the single predicate change against the frozen compiler, unchanged
original compilation, altered-parent rejection and descendant provenance.
The complete matrix is recompiled under a new manifest before execution.
