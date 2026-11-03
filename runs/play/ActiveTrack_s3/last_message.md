Done.

**Result:** ActiveTrack (seed 3) completed successfully in a single tracking call.

- **Start:** target at NDC (0.574, −0.488) → 96.4 px off-centre
- **End:** target at 1.46 px, episode ran the full 500-step budget with `lost=False`
- **Quality:** mean error 4.27 px, worst (initial) 96.4 px — the loop converged and never dropped the target

The whole task was one `track(steps=state().steps_left)` call using the velocity-feedforward closed loop; nothing else was needed.