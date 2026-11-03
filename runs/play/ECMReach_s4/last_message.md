Task complete.

- **Mode**: `move` (ECMReach), world scale 1.
- **Action**: single `move_to(desired_goal)` with `step_clip=0.01` (full 1 cm/step) and `tol=0.001`.
- **Result**: 5 steps used, `goal_dist` 0.0476 → 0.0039 (inside the 0.005 success radius), `terminated=True`.

Well inside the 50-step budget, no calibration or probing needed.