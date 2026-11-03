Done. The ActiveTrack task completed successfully on the first control call:

- **Initial state**: target at NDC (0.595, -0.129), 77.9 px from centre, mode `track`, 500 steps available.
- **Action**: one closed-loop `robo.track(steps=500, tol_px=1.0)` call using the velocity-feedforward servo.
- **Result**: target never left the frame (`lost=False`), mean error **3.86 px**, final error **3.04 px** — roughly half the official oracle's ~11 px average on this task. The episode ended by exhausting the full 500-step budget with the target still tracked, which is precisely the success condition for ActiveTrack.