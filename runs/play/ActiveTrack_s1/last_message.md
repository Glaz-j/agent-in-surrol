Done. ActiveTrack completed successfully:

- **Mode check**: `track`, 500 steps available, target in view at NDC (0.576, −0.5), 97.6 px error at start.
- **Control**: one `robo.track(steps=500)` call closed the loop with the velocity feedforward term.
- **Result**: `lost=False` for the entire episode, final error **0.62 px**, mean **1.55 px**, worst 97.6 px (only the initial frame before converging).
- The episode ended at step 500 with `truncated=True`, which is the normal successful terminus for ActiveTrack (target kept in view for the full budget).