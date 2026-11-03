Success. The episode ended with the benchmark's own predicate firing at step 34 of 50.

**Trajectory summary:**
1. **Hover + align** (8 steps): moved to `grasp_point + 2.5u` in z while turning the tool from yaw 1.5709 → 1.2342 (matching `object_yaw`, error 1.2°).
2. **Grasp descent** (9 steps): slow descent (0.3u/step) to the exact `grasp_point`.
3. **Close** (4 steps): jaws stopped at 0.156 rad with `jaws_blocked=True` — solid contact.
4. **Lift** (9 steps): +3.5u straight up holding `gripper=-1`; `holding=True` confirmed, jaw frozen at 0.144.
5. **Transport** (4 steps before success): aimed the tip at `desired_goal − (achieved − tip)` using the live rigid offset; the needle's tracked point crossed the goal tolerance at step 34 while still gripped.