The episode ended in failure at the step limit (goal_dist 0.12, step 50/50).

**What worked:** arm 1 travelled to its grasp point with yaw aligned, descended, closed (jaw latched at 0.154 with `jaws_blocked`), lifted to create the constraint (`holding=True`), and carried the bar the full 0.26 units to the midline.

**What broke the episode:** the handoff.
- Arm 0's descent to the live grasp point (2.653, 0.009, 3.625) stalled **0.0246 short** — the open jaws ran into the bar/arm 1's tool at bar height.
- At that pose the yaw servo reported `angle_reached=False`, leaving the tool 38° off the object's yaw, so the jaws came down beside the bar and closed to 0.0 (jaw 0.694 → 0.0, `jaws_blocked=False`) — a clean miss.
- Arm 1's release then dropped the bar at the midline (2.654, −0.029, 3.598) with only 8 steps remaining.

**Budget:** 28 steps were gone by the end of the carry (the carry itself burned 10, stalling against psm2's y-limit at y≈0), leaving 22 for a handoff that needed a clean vertical descent plus a yaw alignment — and no room for a second attempt. A late re-grab did latch (`grasp_constraint=True`) but the bar slipped out during the final 3-step carry, ending at step 50 truncated.

**For a retry:** the yaw for arm 0 should be finished at the handoff hover point *before* descending (it cannot turn once it is down between the bar and arm 1's tool), and the approach point should be offset in −y/+z so the open jaws clear the bar instead of stalling against it.