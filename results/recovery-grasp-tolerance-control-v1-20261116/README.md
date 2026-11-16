# Frozen single-tolerance comparator

Only the contact-descent tolerance changes to 0.5 mm in the published hand-written
regrasp body. An AST regression test confirms every other statement is unchanged.
The [manifest](../../runs/recovery-grasp-tolerance-control-v1-20261116/manifest.json)
reserves twelve attempts: two binding variants, three tasks, clean/fault. No model
calls, retries, tolerance sweep or source-program edits are allowed.

Compare complete task outcomes and common-success costs with the original v2
comparator, retaining normal regressions and all failures. This is a fixed
parameter control, not a learned method. [Protocol](../../docs/recovery-grasp-tolerance-control-v1.md).
