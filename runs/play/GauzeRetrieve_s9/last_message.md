Episode complete — **GauzeRetrieve succeeded on seed 9 in 31 of 50 steps**.

What happened:
1. **Hover & align** (7 steps): moved above `grasp_point` at 0.8·unit speed with `target_yaw=object_yaw` (the tool couldn't yaw at this pose, but the flat gauze needs no alignment).
2. **Slow descent** (9 steps): down exactly to the grasp point at 0.3·unit — never below it.
3. **Close** (4 steps): jaw opening stopped at 0.22 rad with `jaws_blocked=True` — object caught.
4. **Lift** (9 steps): straight up 3.5·unit holding `gripper=-1`; `state().holding` became `True`, confirming the rigid constraint.
5. **Deliver** (2 steps): computed the live rigid offset `achieved_goal − tip_pos` and servoed the tip to `desired_goal − offset`, driving the gauze's tracked link onto the goal. The simulator's predicate fired immediately (`goal_dist` 0.0249), ending the episode with 19 steps to spare.