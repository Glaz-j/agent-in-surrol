Task complete.

**Summary:**
- **Check:** `state()` confirmed `mode="track"`, target in view at NDC `(-0.209, -0.631)` = 85.1 px from centre.
- **Action:** one `track(steps=50, tol_px=0.6)` call — the closed-loop camera-velocity servo.
- **Result:** converged in **15 steps**, final error **0.10 px**, `success=True`, `terminated=True`, target never lost. Final image shows the target cube dead-centre.