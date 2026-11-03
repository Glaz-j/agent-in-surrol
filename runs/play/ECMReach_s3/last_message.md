Task complete on the first action.

- **Task:** ECMReach (seed 3) — drive the endoscope tip onto the goal point
- **Start:** (0.4994, 0.0000, 0.7002), 0.0743 from goal
- **Action:** one `move_to` servo to `desired_goal` at full `step_clip` (0.01), `tol` = 0.2 × success radius
- **Result:** reached in **8 steps** (of 50), final distance **0.00063** vs success radius 0.005 → `success = terminated = True`