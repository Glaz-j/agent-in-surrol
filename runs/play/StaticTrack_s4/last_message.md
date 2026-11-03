Task complete.

**Result:** StaticTrack seed 4 succeeded.
- Initial error: 163.7 px (target at NDC [-0.946, 0.861], near the top-left corner of the frame)
- Approach: a single `robo.track(steps=50, tol_px=0.6)` closed-loop call — no manual `cvc` probing needed, since the sign convention and gain are already known
- Final error: **0.24 px**, well inside the 1.28 px success radius
- `terminated=True`, `success=True`, target not lost, 22 of 50 steps used