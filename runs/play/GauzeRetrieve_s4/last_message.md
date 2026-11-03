**Task complete — GauzeRetrieve succeeded.**

Execution summary (30 of 50 simulator steps used):

| Phase | Action | Result |
|---|---|---|
| Hover | Tip → grasp_point + 2.5u, jaws open | reached in 6 steps |
| Descent | Tip → exact grasp_point (slow 0.4u/step) | reached in 7 steps |
| Grasp | `set_gripper(True, steps=4)` | jaw stopped at 0.221 rad, `jaws_blocked=True` |
| Lift | Tip → +3.5u, gripper held at -1 | `holding=True` — rigid constraint latched |
| Transport | Horizontal at lift height (0.7u/step) | reached in 5 steps |
| Final | Live error correction (err ≈ [0.001, 0.000, 0.055]) → goal point | success fired at step 30, `goal_dist = 0.0048` |

Key decisions: I skipped yaw alignment (gauze is a flat pad, no alignment needed), used the closed-loop servo with a live `achieved_goal` correction for the final placement, and never released the gripper — the goal is a point in mid-air, so success is judged while the gauze is still held.