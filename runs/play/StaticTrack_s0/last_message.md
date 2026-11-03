Task complete.

**StaticTrack (seed 0) — success in 14 of 50 steps.**

One purposeful call did all the work: `robo.track(steps=state().steps_left, tol_px=0.6)`, the closed-loop camera servo with a velocity feedforward term.

| metric | start | end |
|---|---|---|
| image error | 86.70 px | **0.505 px** |
| target NDC | (0.609, −0.297) | **(0.0039, 0.0004)** |
| goal_dist | 0.677 | **0.0039** (threshold 0.01) |

The target was in view the whole time (`lost=False`), and `terminated=True` / `success=True` confirm the simulator's own predicate fired. `tol_px=0.6` was set tighter than the task's 1.28 px success radius so the predicate would trip a step or two before the proportional term stalled — which it did, leaving 36 steps unused. A second call was spent only to read the final state and confirm.