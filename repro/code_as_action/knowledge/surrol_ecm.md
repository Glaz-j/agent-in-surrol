# Operating knowledge: SurRoL ECM (the endoscope arm)

The ECM is **not** a PSM. It is a 4-joint endoscope with a camera on the end:
no jaws, no `set_gripper`, no `holding`, no object. It is modelled by its own
class, `EcmRobot`, with its own primitives. `state()` has different fields too.

`state().mode` tells you which half of the API the task uses:

| mode | task | primitive | what the task scores |
|---|---|---|---|
| `"move"` | `ECMReach` | `move_to(xyz)` | `achieved_goal` = the end-effector position |
| `"roll"` | `MisOrient` | `roll_to(deg)` / `roll_by(deg)` | `achieved_goal` = `misorientation`, radians |

Calling the primitive of the other mode is an error, not a silent no-op.

Everything below was measured against the official oracle on the same seeds.

## 1. Units and speed

`SCALING = 1` for every ECM task, so world units *are* metres here (the PSM
tasks use 5). Read `state().world_scale` rather than assuming.

| channel | full-scale step | note |
|---|---|---|
| `move_to` (ECMReach) | `0.01 * world_scale` = 1 cm | realised ≈ 0.87 cm/step |
| `roll_to` / `roll_by` | 3 degrees | realised ≈ 2.76 deg/step |

`step_clip` on `move_to` is capped at the single-step limit. The official
oracle only uses 20 % of it, which is why it needs 10–49 steps for a task that
takes 2–12 at full speed.

## 2. `ECMReach` — one call, then stop

```python
st = robo.state()
robo.move_to(list(st.desired_goal), step_clip=0.01 * st.world_scale,
             tol=0.2 * st.success_radius, max_steps=40)
```

That is the whole task (measured 40/40, 2–12 steps).

* `state().achieved_goal` **is** the end-effector position and
  `state().desired_goal` **is** the target, both already in world units. There
  is nothing to convert and no offset to add — unlike the PSM tasks, where
  `desired_goal` may be a fixture rather than the object.
* The success radius is `0.005`. A `tol` of 1 mm leaves margin. Do not chase
  `reached=True` on a run that ended in success: the episode stops as soon as
  the success predicate fires, which is 5× looser than `tol`, so a winning run
  reports `terminated=True` and `reached=True` together.
* The arm pivots about a fixed remote centre, so the real path between two
  points is an arc. Ignore that: `move_to` re-solves the inverse kinematics
  every step, so you name a straight-line target and it works.
* A target outside the reachable cone is **not** clamped: the servo pushes at
  its limit for 3 steps, notices the lack of progress, and returns
  `reached=False`. It does not drift.

## 3. `MisOrient` — calibrate, then extrapolate

Only the roll joint can move, and the joint limits are +-90 degrees.

The trap: the task scores `misorientation` (the in-plane rotation of the view),
**not** the roll angle. The two differ by a constant that is different on every
seed, because the other three joints are randomised:

| seed | initial roll | initial `misorientation` | roll angle that scores 0 |
|---|---|---|---|
| 0 | 4.0° | −4.7° | −0.7° |
| 4 | 19.3° | −23.8° | −4.5° |
| 5 | 37.7° | −32.2° | +5.5° |
| 6 | −41.2° | +41.4° | +0.2° |

So `roll_to(0)` is wrong. Write the constant out of the data instead:

```python
before = robo.state()
probe  = robo.roll_by(6.0)          # Roll carries misorientation_before/_after
after  = robo.state()

d_mis  = math.degrees(after.misorientation - before.misorientation)   # degrees!
d_roll = after.roll_deg - before.roll_deg
slope  = d_mis / d_roll             # measured −0.999; a pure roll joint gives exactly −1
target = after.roll_deg - math.degrees(after.misorientation) / slope
robo.roll_to(target, max_steps=30)
```

Measured 40/40, 4–20 steps. The official oracle walks 0.9 deg/step in whatever
direction shrinks `|mis|` and manages only 16/20 — it runs out of budget on the
seeds whose initial roll is far from the answer.

Three details that matter:

1. **Convert to a common unit before dividing.** `misorientation` is radians and
   `roll_deg` is degrees. Dividing them raw gives a "slope" of 0.017, and using
   that turns the arm 57× too far. This is the single most likely bug here.
2. **The slope is −1, always, and it does not drift during an episode.** One
   probe at +6 degrees is enough; a second round is only insurance. Sign
   convention: a *positive* roll change *lowers* `misorientation` by the same
   amount.
3. **Stop when `terminated` fires, not when `reached` does.** The success radius
   is 0.01 rad = 0.57 deg; the servo's `tol_deg` default is 0.1 deg, so the
   episode usually ends before the joint settles. `reached` accounts for this
   (`reached` is true when the task succeeded first), but `terminated` is the
   signal to trust.

## 4. What a good ECM program looks like

```
1. st = robo.state()                  # mode, eef_pos, misorientation, roll_deg, goal_dist
2. if st.mode == "move":  move_to(st.desired_goal)   -> done, no loop needed
3. if st.mode == "roll":  probe with roll_by, read the slope, roll_to(target)
```

Budget: 50 steps. The measured experts use 2–12 (`ECMReach`) and 4–20
(`MisOrient`). There is a lot of slack — spending 3 steps on a calibration
probe is always cheaper than guessing.