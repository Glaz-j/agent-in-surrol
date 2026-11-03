**Result: success (ActiveTrack, seed 6)**

- **Mode check:** `state().mode == "track"` → used the `track` servo, one call over the full budget.
- **Run:** 500/500 steps, `lost=False`, `truncated=True` (episode ended on budget, not by losing the target).
- **Accuracy:** error went 92.8 px → **0.21 px** final, **mean 1.37 px** over the whole episode — well under the ~2 px expert reference (official oracle averages ~5.6 px).
- **Win condition met:** the target stayed in view for the entire 500-step budget, which is what ActiveTrack requires.