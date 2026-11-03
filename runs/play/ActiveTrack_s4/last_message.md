Done. ActiveTrack completed successfully:

- **Initial error**: 103.65 px (target at NDC `[0.80, -0.12]`, off to the right of frame)
- **Action**: one `robo.track(steps=500)` call — the built-in closed loop with velocity feedforward
- **Result**: `lost=False`, `truncated=True` after the full 500-step budget, `mean_px=1.79`, `final_px=0.17`

The target stayed in the camera frame for the entire episode, which is this task's success condition. The mean tracking error of 1.79 px is well below both the expert's ~2.07 px and the official oracle's ~5.6 px benchmark on this task.