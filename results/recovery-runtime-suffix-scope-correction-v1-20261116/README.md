# Scope-correct admission of unchanged recovery proposals

The original three-request generation remains recorded as two rejected tool
submissions and one timed-out request. Its complete audit accounts for **75,613
known tokens and one unknown token cost**. No request is retried here.

The rejection was an interface defect: the monitor validator treated locally
bound list-comprehension variables as undeclared external inputs. A separate
scope-aware validator fixes this and retains the previous body checks, monitor
restrictions and native candidate checker. Four tests pass in the native
environment, including source-expression preservation and rejection of local
name leakage, use before binding and private/identity access.

Both returned submissions now pass validation. Their **four unmodified
body/predicate pairs compile on all six original source programs: 24/24
applications**. No body, predicate, threshold or budget calculation has been
manually repaired. The blind branch still has no candidate. This correction
consumes **zero new model calls and zero native episodes**.

The correction is post-generation. Compilation establishes executable admission,
not recovery effectiveness. The primary screen retains six candidate positions
and 48 cases each, with 192 eligible executions and 96 unsupported positions.
It cannot estimate a context-versus-blind treatment effect from the missing
branch. Every executable candidate must still be compared against the fixed
38/48 progress controller, with all costs, failures and regressions retained.

[Correction protocol](../../docs/recovery-runtime-suffix-scope-correction-v1.md) /
[Original generation and costs](../recovery-runtime-suffix-synthesis-v1-20261116/README.md) /
[Compiled applications and manifest](../../runs/recovery-runtime-suffix-scope-correction-v1-20261116/manifest.json) /
[Reconstruction audit](final-audit.json)
