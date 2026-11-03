Episode ended as a failure.

**What happened**

| Phase | Steps | Outcome |
|---|---|---|
| Both arms travel + yaw align | 5 | ✅ psm1 → handoff hover (2.594, 0.030, 3.663); psm2 → above block, yaw 2.251 |
| psm2 descend / close / lift 0.10 | 9 | ✅ grasp worked, `holding=True` after lift |
| psm2 lateral carry → midline | 5 | ❌ block fell back onto source peg |
| Re-pick (jaws open this time) | 17 | ✅ closed properly (jaw 1.26→0.39, blocked), `holding=True` after lift |
| psm2 lateral carry → midline | 4 | ❌ block fell again |

**Root cause**

The rigid grasp constraint only exists while the object is above `goal.z + 0.01·world_scale` = 3.5405 + 0.05 = **3.5905**. My 0.10 lift put the block base at 3.609–3.622 — a margin of only ~0.02. That survived the vertical lift but was lost on the first lateral step, where the block droops/breaks finger contact and the constraint is silently dropped. The measured recipe specifies a **0.15 (3.0·unit) lift**, which would have given a 0.07 margin.

**Why it couldn't be salvaged**

The block sits at y = −0.127 (reachable only by psm2) and the goal is at y = +0.065 (reachable only by psm1), so a midline handoff is mandatory and the block needs 0.192 of travel. At the hard clip of 0.05/step, the minimum remaining pipeline (re-pick 7 + lift 3 + carry 3 + psm1 close 3 + deliver 2 + settle 6) is ~22 steps, but only 14 remained after the two failed carries. Nothing else on the board was movable in a way that could shortcut this (psm2 cannot pass y ≈ 0, and the target peg is 0.0175 higher than the source peg, so a push/slide could not satisfy the distance tolerance either).