# Schema-corrected refinement with identical messages and model settings

The [manifest](../../runs/recovery-grasp-refinement-v2-20261116/manifest.json)
freezes two corrected requests. Each is mechanically compared with the previous
failed-contract request: messages and model controls are identical; the only
change removes identifier-only constraints from the four other string fields.
Request sizes are 124,187 and 25,610 bytes. New budget: two model calls, no native
rollouts, no retries and no manual output edits.

The [failed predecessor](../recovery-grasp-refinement-v1-20261116/README.md)
remains charged at two calls and 47,478 tokens, in addition to the first synthesis
and its native screen. This correction does not admit any old rejected output.
All candidates still require native compilation and the complete clean/fault
screen before transfer can be considered. [Protocol](../../docs/recovery-grasp-refinement-v2.md).
