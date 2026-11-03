Episode finished successfully.

**What happened (37/50 steps used):**
1. **Read geometry** — `state(0).grasp_point` and `state(1).grasp_point` turned out to be the two needle-end targets at the handoff line (needle centred at y≈0), and `state(1)`'s live value already carried the documented +4 mm x correction.
2. **Drag + approach** — `move_to_both`: psm1 (holding, gripper −1) dragged the needle to `[2.878, 0.087, 3.631]` while psm2 flew to a low hover over its grasp point (7 steps, both `reached`).
3. **Rotate** — psm2 pitch −90° → −32° (servo converged, `angle_reached=True`); jaw axis (world x) is pitch-invariant, so the grasp alignment was preserved. Re-read the live grasp point after the rotation (it shifted 1.5 mm).
4. **Descend + close** — tip onto `[2.8757, −0.0866, 3.6134]`; jaw closed 0.698 → **0.152**, `jaws_blocked=True` → needle between the fingers.
5. **Handoff** — opened psm1 first: `holding1` flipped to **True** on the next step with only 0.8 mm drift; then psm1 retreated along −x while psm2 lifted 0.10.
6. **Carry** — computed the live tip→link1 offset `[0.0024, 0.0003, −0.0003]` and drove psm2's tip to `goal + offset` (y capped at −0.249 to stay inside psm2's reach); success fired at `goal_dist = 0.0166` on step 37.