The episode is over and I've reported the failure.

**What happened**

| Phase | Result |
|---|---|
| Hover + yaw align (7 steps) | `reached=True`, yaw converged to 1.495 rad (I used the π-equivalent `object_yaw+π`, saving ~5 steps) |
| Slow descent (9 steps) | `reached=True` at `grasp_point` |
| Close (4 steps) | `jaws_blocked=True`, jaw at 0.167 rad ✅ |
| Lift (9 steps) | `holding=True`, object lifted with the tool ✅ |
| Transport | **Failed** — target z=3.888 was above the ~3.725 workspace ceiling; arm stalled 21 steps → truncation at 50 |

**Root cause:** after the lift I recomputed `high = state().grasp_point[2] + 3.5*u`. `grasp_point` is live — it tracks the held object — so it had risen from 3.538 to 3.713, pushing the carry height to 3.888, outside the arm's reach. The carry height must be frozen at the pre-lift grasp point (z ≈ 3.713).

**What to keep for a rerun:** the grasp recipe itself is validated — the hover-turn, slow descent to the exact `grasp_point`, 4-step close, and lift all worked on this seed (29 steps, leaving 21). Only the transport height needs the frozen constant, after which the plan is ~3 steps to `place_point` x/y at z=3.713 plus a 6-step release above the target peg (~38 steps total, within the 50-step cap).