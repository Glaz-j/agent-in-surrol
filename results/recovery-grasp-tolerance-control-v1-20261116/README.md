# One contact-tolerance change repairs PegTransfer without normal regressions

All **12 attempts** passed the [complete audit](final-audit.json), including
native execution and strict rejection/error checks. Each variant uses the same
three tasks and clean/fault cases as its original v2 comparator.

| Hand-written controller | Clean successes | Fault successes | Steps, six cases | Queries, six cases |
|---|---:|---:|---:|---:|
| Original regrasp, either binding variant | 3/3 | 1/3 | 242 | 111 |
| Contact tolerance 0.5 mm, no binding update | 3/3 | 2/3 | 241 | 112 |
| Contact tolerance 0.5 mm, fixed xy update | 3/3 | 2/3 | 241 | 112 |

The sole body change rescues **source-100 PegTransfer under the gripper fault**.
Its recovery consumes 12 physical steps, and the original suffix completes the
task at 46/50 steps. NeedlePick retains its previous successful 10-step recovery;
BiPegTransfer still fails at the horizon. All three clean cases retain success
and have no recovery invocation. Four common successes with v2 retain exactly
145 physical steps and 65 public queries per binding variant. The aggregate
one-step reduction across all six cases is not a paired-success speed claim.

New cost: **12 native attempts, 482 steps, 224 public queries, zero model calls**.
No retries, rejected native calls or unknown costs remain. Both binding variants
have the same six-case outcomes; they are not twelve independent task settings.

This result establishes a stronger simple comparator on exposed development
cases. It does not establish an automatically discovered method or transfer.
The full generated-candidate screen must be compared with it before attributing
benefits to more complex recovery logic.

Only the contact-descent tolerance changes to 0.5 mm in the published hand-written
regrasp body. An AST regression test confirms every other statement is unchanged.
The [manifest](../../runs/recovery-grasp-tolerance-control-v1-20261116/manifest.json)
reserved twelve attempts: two binding variants, three tasks, clean/fault. No model
calls, retries, tolerance sweep or source-program edits are allowed.

Compare complete task outcomes and common-success costs with the original v2
comparator, retaining normal regressions and all failures. This is a fixed
parameter control, not a learned method. [Protocol](../../docs/recovery-grasp-tolerance-control-v1.md).
