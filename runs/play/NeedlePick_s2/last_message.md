Episode complete — **success**.

Recap of the policy that solved NeedlePick (32/50 steps):
1. **Hover + yaw alignment**: moved to `grasp_point + 2.5u` with `target_yaw=object_yaw`, turning 101° while travelling (7 steps, yaw error 1.3°).
2. **Slow descent** onto the exact grasp point at `0.3u`/step (9 steps).
3. **Close** jaws: opening latched at 0.155 rad with `jaws_blocked=True` (4 steps).
4. **Lift** 3.5u with `gripper=-1`; `holding` became `True` (9 steps).
5. **Transport** with live feedback — target = `tip + (desired_goal − achieved_goal)` — reaching `goal_dist` 0.0081 < threshold on the lateral leg (3 steps), which terminated the episode.