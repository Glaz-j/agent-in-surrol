NeedlePick finished successfully.

**What worked:**
1. **Hover + turn** (7 steps): moved to `grasp_point + 2.5u` at 0.8u/step while rotating the tool to `object_yaw` (−0.261 rad) — the yaw servo converged with 0.025 rad error, so the jaws straddled the needle.
2. **Descent** (9 steps): straight down to `grasp_point` at 0.3u/step, no overshoot.
3. **Close + lift** (13 steps): jaws closed to 0.154 rad (`jaws_blocked=True`), then a 3.5u lift with `gripper=-1` — `holding=True` confirmed the rigid grasp.
4. **Deliver** (1 step): used the live tip→object offset (achieved_goal − tip) to aim the tip so the needle's grasp link landed exactly on the goal. The success predicate fired on that step, with 20 simulator steps to spare.