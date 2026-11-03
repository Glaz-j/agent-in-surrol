Done. The `ActiveTrack` episode completed successfully in a single motion call:

- **Initial state**: target at NDC (0.72, −0.41) — 106.4 px off-centre, in view.
- **Control**: one `robo.track(steps=500, tol_px=1.0)` call, the closed-loop P + velocity-feedforward camera servo.
- **Result**: target never lost (`lost=False`), full 500-step budget consumed (`truncated=True`), final centroid error **0.55 px**, mean **3.7 px**, worst **106.4 px** (the initial transient as the camera swung onto the target).

This meets the task's success criterion — the moving target stayed in the endoscope's view for the entire budget — with tracking accuracy roughly 1.5× better than the reference controller's ~5.6 px average.