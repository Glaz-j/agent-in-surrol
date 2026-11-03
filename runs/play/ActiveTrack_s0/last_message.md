Done. **ActiveTrack succeeded.**

The task was already in `track` mode, so no mode check or planning was needed beyond confirming the state:

| Step | Action | Result |
|---|---|---|
| 1 | `robo.state()` | mode=`track`, 500 steps left, target at NDC (0.624, −0.584), 109.4 px error, in view |
| 2 | `robo.track(steps=500, tol_px=1.0)` | 500 steps used, **lost=False**, mean 3.38 px, final 0.99 px |
| 3 | `robo.state()` verification | `done=True`, `lost=False`, `in_view=True`, error 0.99 px |

The success criterion for ActiveTrack is keeping the target in view for the entire 500-step budget — the target was never lost, and the closed-loop tracker (proportional term plus velocity feedforward) held a mean error of 3.4 px over the run, well below the official oracle's ~5.6 px average. Two motion calls and one verification call was all it took.