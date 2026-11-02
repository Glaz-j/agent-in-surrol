# Operating knowledge: SurRoL endoscope tracking (StaticTrack / ActiveTrack)

Read `surrol_ecm.md` first for the ECM arm itself. This document covers the two
tasks whose observation is **an image**, not a coordinate.

## 1. The observation is a mask centroid, not a pose

Both tasks rebuild `achieved_goal` on every step from the segmentation mask:

```python
_, mask = self.ecm.render_image()
in_view, centroids = get_centroid(mask, self.obj_id)     # normalised image coords
achieved_goal = np.array([centroids[0], centroids[1], self.ecm.wz])
```

* Frames are 256x256 and `centroids` are `(u - W/2) / (W/2)`, so they run -1..+1
  with `(0, 0)` at the centre. **1 NDC unit = 128 px.**
* Careful with units: SurRoL's own `homo_delta` (and the `Pixel error: ...` line
  the official code prints) multiplies the centroid by **256**, i.e. it counts
  half-pixels. Everything in this repo (`image_err_px`, `tol_px`, `mean_px`) uses
  true pixels, so the official number is 2x ours.
* `desired_goal` is `[0, 0, 0]` for both tasks: the job is to put the target's
  centroid at the frame centre.
* `in_view = False` means the target left the frame. The official code then
  replaces the centroid with a projection of the object's world position. Those
  numbers stay usable as a *direction*, and can exceed +-1 - that is not an
  error.
* `achieved_goal[2]` is `ecm.wz`, a roll correction. `_is_success` computes
  `misori = |ag[2] - ag[2]|`, which is 0 by construction, so **wz never affects
  success**. Never include it in a distance: `|achieved - desired|` with the
  third component gives a constant >= 0.05 that has nothing to do with the task.
  `state().goal_dist` already drops it.

`look()` returns the same numbers without spending a simulator step (the tasks
render every step anyway; the frame is cached), and `image()` returns the RGB
frame itself, also free.

## 2. The action is a camera velocity in image space

`cvc(pan, tilt, dolly)`, each in [-1, 1]. Measured on `StaticTrack` seed 0, one
step, magnitude 0.5:

| axis | name | delta (u, v) NDC | delta px | NDC per unit |
|---|---|---|---|---|
| `a[0]` | pan | +0.0236, -0.0019 | +3.02, -0.24 | **0.0473** |
| `a[1]` | tilt | -0.0005, +0.0210 | -0.07, +2.69 | **0.0420** |
| `a[2]` | dolly | -0.0002, +0.0001 | -0.02, +0.01 | 0.0004 |

* Both useful axes are **positive**: a positive value moves the centroid toward
  +u / +v. If the target is at `u = +0.6`, you want `pan = -0.6 / 0.045`, not
  `+`. (This is a normalised centroid, so it moves *with* the command; it is not
  "the scene slides the other way".)
* The axes are almost decoupled: the cross term is about 8% of the main one.
* `dolly` does not move the centroid at all - it translates along the optical
  axis, and a centroid is scale invariant. Leave it at 0; it only burns depth.
* Full stick is 0.047 NDC = **6 px per step**. Anything that needs more than 6 px
  needs more than one step.
* The gain drifts about +-10% with depth and off-axis angle. With a closed loop
  that does not matter; with an open-loop plan it does.

## 3. StaticTrack - the target does not move (50 steps)

Success is `norm((u, v)) < 0.01` (1.28 px), checked every step, and the episode
ends the moment it holds.

```python
st = robo.state()
robo.track(steps=st.steps_left, tol_px=0.6)
```

`tol_px=0.6` is deliberately tighter than the task's 1.28 px: `track` stops
proportional, so it stops with a small residual, and you want the success test
to fire a step or two before the loop gives up.

* Measured: **40/40**, seeds 0-39, **3-22 steps** (median 14), final error
  0.03-1.24 px. The official oracle manages 9/10 on seeds 0-9 (seed 6 fails).
  The whole 40-seed sweep runs in about 36 s on CPU.
* The target can start **outside the frame** (seed 4 sits at |centroid| = 1.28 at
  reset). `look().in_view` is then `False` and the numbers come from the world
  projection. That is still enough to turn towards; do not report "no target".

## 4. ActiveTrack - the target keeps moving (500 steps)

It is **not** a `GoalEnv`: `_get_obs` returns a flat array, there is no
`achieved_goal` dict, and `info['is_success']` is **always 0**. `done=True`
means the target left the frame, i.e. **failure**. The reward is dense,
`1 - (|centroid| + 0.1*|wz|)`, but the only terminating event is losing it.

The target is advanced 10 physics steps per env step along a B-spline, which is
about **3.9 px per step** on the image, against a camera limit of 6 px per step.
It can be caught, but not comfortably.

**The task is not reproducible.** `Trajectory(self.workspace_limits, seed=None)`
calls `np.random.seed(None)`, i.e. it reseeds the *global* RNG from system
entropy. Three resets with `seed=0` gave initial errors 45.5 px, 103.8 px and
56.7 px. (`generate_trajectory` restores the RNG state at the end, so the 18
distractor cubes are reproducible; only the trajectory and the target's start
are not.) Consequence: the seed is nominal, and a result has to be reported as
"k repetitions", not "n/10".

```python
robo.track(steps=robo.state().steps_left)     # runs until the budget is gone
```

`lost=False` at the end is the pass criterion; `mean_px` is a quality score.

Measured over 10 independent runs (500 steps each): the expert **never loses
the target** and averages **2.07 px** (0.72-3.63). The official oracle, on the
same protocol, also never loses it and averages **5.61 px** (4.12-7.52). On four
*identical* trajectories (pinned RNG, `track_probe.py`) it is 4.90 px vs
**1.60 px** - a clean 3x.

## 5. The control law inside `track()`

```
err   = target - c
v_hat = (c - c_prev) - 0.045 * a_prev      # the target's own image velocity
a     = clip(0.9 * err / 0.045 - v_hat / 0.045, -1, 1)
```

The first term is proportional. The second is a velocity feedforward: the
centroid moves by `0.045*a + v_target` per step, so subtracting what the last
command should have produced leaves the target's own motion, and cancelling it
removes the one-step lag that a pure P loop always has.

Measured on four pinned trajectories, 200 steps each, `mean_px`:

| `ff` | 0.0 | 0.5 | **1.0** | 1.5 |
|---|---|---|---|---|
| mean px | 6.59 | 4.71 | **3.19** | 4.53 |

1.5 overshoots (the velocity is estimated one step late). On `StaticTrack` the
target is still, the feedforward is ~0, and the result is unchanged (40/40).

`cvc` is for probing this response by hand; `track` is the same loop with the
bookkeeping done. Do not script it yourself.

## 6. Budget and pitfalls

* `look()` and `image()` cost **no** steps. `cvc` costs one step per unit of
  `steps`; `track` spends the whole budget it is given.
* `track(steps=state().steps_left)` is the right call in both tasks. In
  `StaticTrack` it returns early on success.
* `StaticTrack` ends with `terminated=True` (success). `ActiveTrack` ends with
  `truncated=True` (budget) or `terminated=True` + `lost=True` (failure).
* `state().success` is only meaningful in `StaticTrack`. In `ActiveTrack` it
  stays `False` forever - read `lost` instead.
* After the episode ends every stateful tool raises; read `state()` once, then
  stop.

## 7. What a good program looks like

```
1. st = state()                       # mode must be "track"
2. if this is StaticTrack and st.success: return
3. track(steps=st.steps_left, tol_px=0.6 if static else 1.0)
4. report ok/success/lost and the px errors; do not retry after lost
```

There is nothing to plan and nothing to sequence. The whole difficulty of these
two tasks is (a) knowing that the observation is a centroid in NDC and
(b) knowing that the command sign is positive. Both are above.