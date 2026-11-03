Task succeeded on the first attempt.

- **Task:** StaticTrack (seed 2) — keep the target cube's centroid at the image centre
- **Action:** a single `robo.track(steps=state().steps_left, tol_px=0.6)` closed-loop call
- **Result:** `success=True, terminated=True` after 14 of 50 steps
- **Final image error:** 0.535 px (well inside the 1.28 px success radius), `lost=False`