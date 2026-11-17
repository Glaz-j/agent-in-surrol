# Batch 073: complete trace-linked failure review

This attenuation batch contains 30 attempts: **29 native successes and one unsuccessful physical execution**. No host/provider interruption or unknown usage occurs. This is partial B2 coverage, not a complete-panel ranking.

The [validated review JSON](cause-review.json) has SHA256
`f39df5075da054f498ef7e4ae5814bea7f17d39476eccce526cb021af1184f9b`. See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

NeedlePick 871004 CodeAct high exhausts the 50-step horizon before goal transport. The first received response contains two distinct blocks: both refresh state and perform approach/descent/closure, while only the second adds lift. This is not byte-identical pickup-block replay. The first closure ends at step 25 without holding; the second closure ends at step 42 without holding. The subsequent lift establishes holding but exhausts the horizon at step 50 before reaching its local target. The native goal remains incomplete. Both executed cells map exactly to the received blocks and return normally.

Direct tools, ReAct, CaP and native PyRUA succeed on this same scene. These are different sampled policies; their outcomes do not isolate the causal effect of a particular code change. No controller change, extended horizon or replacement was run. Received response structure does not establish model-versus-proxy origin.

## B2_NeedlePick_s871004_codeact_high_r0

The first received response contains two different executable blocks, each mapping exactly to its executed Python cell. Both refresh state and attempt hover/descent/closure; only the second includes a subsequent lift. They are neither byte-identical blocks nor two copies of a complete pickup/lift sequence. Twelve attenuation-window commands are exposed and changed.

The first hover ends at step 12 with position reached=false (final_dist=0.0012511285790910104) and angle_reached=true. Descent reaches at step 21, and closure through step 25 remains unheld at the sampled endpoint. No lift occurs in this first block.

The second block refreshes grasp position and yaw from current state, then executes an open-jaw hover reaching at step 29 and descent reaching at step 38. Closure through step 42 remains unheld at that sampled endpoint. Its subsequent closed-jaw lift uses the final eight available steps, ending at step 50 with holding=true but reached=false (final_dist=0.016073511910581074). The native goal remains incomplete with goal_dist=0.13075 and truncation. No goal-transport command executes.

Both Python turns and finish return normally. Two online requests report 23,815 tokens with complete usage and no provider failure. This is horizon exhaustion after two state-refreshed approach/closure sequences and a final lift, distinct from byte-identical pickup-block replay. The second response contains only a textual failure summary. The received multi-block payload does not establish model-versus-proxy origin. No controller modification, longer horizon or replacement was run.
