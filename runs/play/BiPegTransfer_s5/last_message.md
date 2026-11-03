Episode finished as a failure.

**What happened:**
- **Phase 1 (steps 0–6):** Both arms travelled simultaneously toward the block; psm2 aligned its jaws to `state(1).object_yaw` (2.6084) during the move. 6 steps.
- **Phase 2 (steps 6–18):** psm2 descended onto its grasp point. The descent should have cost ~5 steps but burned 12 — the yaw servo kept chasing a 0.03 rad residual and never converged (`angle_reached=False`), eating 7 extra steps of the 50-step budget.
- **Phase 3 (steps 18–26):** Closed psm2 (jaw 0.632 → 0.149, blocked) and lifted 0.15 → `holding=True`, constraint created. 8 steps.
- **Phase 4 (steps 26–31):** Carried psm2 to the midline (y → −0.015); no slide at all, link1 tracked to [2.7568, 0.0221, 3.6887].
- **Phase 5 (steps 31–36):** psm1 descended onto the live `state(0).grasp_point` and closed (jaw → 0.138, blocked). Position was exact (residual 0.0).
- **Phase 6 (steps 36–38):** psm2 opened and retreated; the block fell anyway.

**Root cause:** psm1's grip never activated. `holding` stayed `False` throughout — the exact silent failure the operating notes warn about ("a jaw that touches on one side only never activates… holding just stays False and the object drops when the other arm lets go"). The most likely culprit is a yaw misalignment: the block rotated slightly while psm2 gripped it (`state(0).object_yaw` drifted from −1.580 to −1.663), leaving psm1's jaws ~5° off `object_yaw + π`. A secondary factor was budget: the stalled yaw servo during psm2's descent removed the slack that would have allowed a safe slow carry and a yaw correction before the final descent.

**Lesson for a rerun:** never pass `target_yaw` for a move whose yaw error is already small (it can diverge and burn the whole `max_steps`), and re-read `state(0).object_yaw` immediately before the receiving arm's final descent, correcting yaw in a short separate bounded move.