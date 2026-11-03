Task complete.

**Result:** `ActiveTrack` finished successfully — the tracker held the moving target cube centred for all 500 steps with `lost=False`.

- **Steps used:** 500 / 500 (full budget, as required — the success condition is staying in view the entire episode)
- **Mean image error:** 1.98 px (official controller averages ~11 px on this task)
- **Final image error:** 0.71 px
- **Final target NDC:** (0.0024, −0.0050), i.e. essentially dead centre
- **Camera roll correction `wz`:** −0.027

The approach was a single `robo.track(steps=state().steps_left)` call, which runs the closed loop internally — proportional term plus velocity feedforward to cancel the target's own ~3.9 px/step drift, always within the 6 px/step camera limit. No hand-scripted `cvc` loop was needed, and the target was in view from step 0 (96.7 px off centre) so there was no re-acquisition phase.