Task complete — **GauzeRetrieve succeeded** at simulator step 36 of the 50-step budget.

Summary of the executed policy:
1. **Hover & align** (6 steps): tip → `grasp_point + 2.5u` in z with jaws open (yaw servo couldn't turn at that pose, but the flat gauze needs no alignment).
2. **Slow descent** (9 steps, `0.3u`/step) onto the exact grasp point.
3. **Close** (4 steps): jaw stopped at 0.22 rad with `jaws_blocked=True` — a solid grab.
4. **Lift** (9 steps, `gripper=-1`): +3.5u in z; `holding=True` confirmed the rigid constraint engaged.
5. **Carry** (6 steps at `0.8u`/step): lateral move at constant height to the place point's x/y.
6. **Rise to goal**: success fired at step 36 during the final ascent, with `goal_dist = 0.0165` and the gauze still held (`object` at `[2.915, -0.048, 3.610]`).