Task complete. 

**NeedlePick — success at step 29/50.**

What the run did, phase by phase:
1. **Hover + rotate (7 steps):** moved above `grasp_point` by 2.5·u and turned the jaws from yaw 1.571 → 0.153 rad to straddle the needle (converged within 1.6°).
2. **Descent (7 steps):** slow 0.4·u/step drop exactly onto the grasp point (dist 0.00004).
3. **Grasp (4 steps):** jaws closed on the needle, `jaw_opening_final` 0.154 and `jaws_blocked=True`.
4. **Lift (9 steps):** +3.5·u straight up with `gripper=-1` — `state().holding` became `True`.
5. **Carry (2 steps):** measured the live tip→achieved offset and servoed the tip to `desired_goal + offset`, ending at goal_dist 0.0023.

The benchmark's own predicate fired mid-carry, so the episode terminated cleanly with 21 steps to spare.