# Closed request-schema failure: no executable refinement candidates

The [final audit](final-audit.json) accounts for **two calls, 47,478 tokens,
zero accepted submissions and zero native rollouts**. Both responses returned
short symbolic labels instead of executable code. Inspection of the frozen
requests confirms a construction bug: all five string properties shared the
same schema dictionary, so adding the 40-character identifier pattern also
restricted `repair_body`, `monitor_expression`, rationale and boundary prose.
`deepcopy` preserved the internal sharing. These results do not measure recovery
quality or the value of feedback. There are no eligible native candidates.

The [schema-corrected follow-up](../../docs/recovery-grasp-refinement-v2.md)
independently copies the properties, retains identical messages and model
settings, and removes the erroneous restrictions from non-identifier fields.
The original costs, request bytes, responses and rejection labels are preserved.

The [frozen manifest](../../runs/recovery-grasp-refinement-v1-20261116/manifest.json)
reserves exactly two additional Astra/high/8192 requests, one per existing branch,
and no native rollouts. Each branch receives its exact previous proposal and
local validation/compilation diagnostics. Both receive explicit identifier
constraints and the distinction between query cost and physical steps.

Matched feedback includes all six original cases plus all first-round candidate
continuations, including every failure, abstention and rejection. Unfed receives
no physical outcomes. Lossless sharing reconstructs every nested record exactly.
Request sizes are 124,403 and 25,826 bytes; token costs will be reported separately.
No response edit, automatic retry or retrospective acceptance of a rejected
first-round candidate is allowed. The native checker is unchanged.

This is an adaptive second development iteration, not an independent search
replicate. A later full 48-slot native screen and separate transfer test remain
necessary. [Protocol](../../docs/recovery-grasp-refinement-v1.md) ·
[First-round complete negative result](../recovery-grasp-synthesis-screen-v1-20261116/README.md).
