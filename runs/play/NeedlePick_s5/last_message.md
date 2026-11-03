Task complete — **NeedlePick succeeded** in 29 of 50 simulator steps.

What worked:
1. **Yaw alignment during the hover** — targeted `object_yaw + π` (2.268 rad) instead of `object_yaw` itself, cutting the turn from ~140° to ~40°, which the servo finished inside the 6-step hover.
2. **Slow final descent** (0.3·u per step) onto the exact `grasp_point`, then a 4-step close that blocked at 0.16 rad — a clean straddle of the needle.
3. **Lift with `gripper=-1.0` held** — this is what created the rigid constraint; `state().holding` flipped to `True` after the 0.175-unit vertical lift.
4. **Short transfer to `place_point`** — the lift left goal_dist at 0.0286 (just outside the 0.025 tolerance); one lateral step toward `place_point` brought it to 0.0076 and the predicate fired at step 29.