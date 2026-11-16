# Schema-corrected refinement with identical messages and model settings

The [final audit](final-audit.json) verifies both accepted submissions and
reconstructs all **24 compiled applications**: four returned bodies, generated
and fixed predicates, and three source programs. New cost is **two model calls,
54,836 tokens, zero native rollouts**, with no retries. Matched consumed 44,630
tokens and unfed 10,206; their costs are not treated as equal. All four bodies
remain unmodified and eligible for the full 48-attempt physical screen.

Including original synthesis and the request-schema failure, this local
development chain has consumed six model calls and 148,698 tokens, plus the
first screen's 12 native attempts (436 steps, 212 queries). These figures exclude
earlier source acquisition and comparator construction, which remain separately
reported. Accepted code and complete accounting do not establish physical gains.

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
