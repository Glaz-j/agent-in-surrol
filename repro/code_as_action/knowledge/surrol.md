# Operating knowledge: SurRoL PSM (single patient-side manipulator)

SurRoL is a surgical-robot simulator built on PyBullet. You drive **one dVRK
PSM**: a long rigid shaft with a two-jaw tool on the end. The camera, the
endoscope arm and the second arm do not exist in these tasks — do not look for
them.

This document is the distilled result of instrumenting the simulator. Every
number here was measured, not guessed.

## 1. Geometry and units

Everything in `state()` is in **world units**, which are metres times
`state().world_scale` (5 for every task here: 1 world unit = 0.2 m). So a
workspace of 0.5 m across is 2.5 world units across.

Two offsets matter and both are already baked into `state()`:

* `tip_pos` is link 8, the point between the jaws. `move_to` servos **this**
  point. It is `0.0102 * world_scale` below the wrist (link 5), which is where
  SurRoL's own oracle waypoints live. `grasp_point` is already converted to
  tip coordinates — do not add or subtract a correction yourself.
* `object_pos` is the object's base link; `grasp_point` is the object's own
  grasp link, which on some tasks is 2 mm away from the base. **Always use
  `grasp_point`, never `object_pos`, as the place to grip.**

## 2. Cost model — read this before planning

Each `move_to` iteration is exactly **one simulator step**, and `state().step`
counts them. `state().steps_left` is the remaining budget; the task truncates at
50 steps for all three Stage-1 tasks. There is no way to get steps back.

`move_to` clips the commanded Cartesian step to `step_clip` world units per
iteration (default `0.4 * 0.01 * world_scale`, i.e. 0.02 = 0.4 unit):

| `step_clip` | speed per step | use it for |
|---|---|---|
| default (`0.4*unit`) | 0.4 unit | lifting a held object, the final descent |
| `0.8*unit` | 0.8 unit | travelling in free space (no object held) |
| `0.3*unit` | 0.3 unit (slow) | the last millimetres of a grasp descent |

So a 6-unit trip in free space costs ~8 steps at `0.8*unit`, not 1. **Plan the
whole trajectory in units before you write the first call.** Rotation is not
free either: the tool turns at up to 30° per step, so a quarter turn costs ~3
steps and a half turn ~6 (see §5).

A useful budget for the four single-arm tasks (measured over 10 seeds,
min/median/max of a correct hand-written policy):

| task | steps | what it does |
|---|---|---|
| NeedleReach | 7 / 7 / 8 | hover above the goal, descend onto it |
| NeedlePick | 30 / 33 / 35 | turn to the needle, pick it, carry it to the goal |
| GauzeRetrieve | 33 / 36 / 38 | pick the gauze, carry it to the goal |
| PegTransfer | 34 / 43 / 47 | pick the block off a peg, carry it over the target peg, release there |

The simulator's own scripted oracle needs 19 / 38 / 34 / 28-43 steps on the same
seeds. 50 is the cap, so GauzeRetrieve and PegTransfer each have ~10 steps of
slack — enough for one retry, not two. Do not add speculative probes.

## 3. The grasp is two-phase — this is the part that fails

SurRoL does not model a gripper that "holds" as soon as it closes. It does this:

1. `set_gripper(True)` closes the jaws. If both jaws touch the object, the
   simulator latches `_activated`; `jaw_opening_final` stops around
   **0.13–0.22** instead of collapsing to ~0.0. That is your first signal.
2. **Nothing is holding yet.** The rigid contact constraint is created by the
   simulator's step callback only once the object has been *lifted* clear of its
   resting height (NeedlePick needs +0.025 world units, GauzeRetrieve +0.0125).
   Only then does `state().holding` become `True`.

Consequences, all of which bite:

* **Every motion call made while holding must pass `gripper=-1.0`.** SurRoL has
  no "hold" action: an action with a non-negative gripper command *opens* the
  jaws and *releases* the object. `move_to` defaults the gripper to whatever
  was last commanded, so a plain `move_to(...)` after closing usually drops the
  object. Pass `gripper=-1.0` explicitly on the lift, the transport and the
  descent.
* **`holding == False` right after `set_gripper` is expected** and does not mean
  the grasp failed. Lift first, then read `state().holding`.
* **`jaw_opening_final` near 0.0 means the jaws closed on air.** `set_gripper`
  returns `jaws_blocked` as a shortcut for "something was between them".

### The measured grasp recipe

Given `s = state()`, `g = s.grasp_point`, `u = 0.01 * s.world_scale`:

```python
robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0,
             target_yaw=s.object_yaw, step_clip=0.8*u)   # hover AND turn
robo.move_to([g[0], g[1], g[2]], gripper=1.0,
             target_yaw=s.object_yaw, step_clip=0.3*u)   # slow descent
grip = robo.set_gripper(True, steps=4)                   # close
robo.move_to([g[0], g[1], g[2] + 3.5*u], gripper=-1.0)   # LIFT, gripper held
```

Turning during the hover is free: the tip is travelling anyway, and the yaw
servo runs on the same steps. Turning at the grasp point costs 3–6 extra steps.

Three failure modes, all measured:

* **Descending below `grasp_point`** (even by 2 mm) pushes the object out from
  between the jaws and the grasp collapses. Do not "go a little deeper to be
  safe". The grasp point is exact.
* **A ~90° yaw error** closes the jaws on empty air: they come down across a
  long thin object instead of straddling it. On NeedlePick this is worth 4 of
  10 seeds. `target_yaw=object_yaw` fixes it; `object_yaw + pi` is the same
  grasp.
* **Closing while still descending from far above** also works, but only if the
  last approach leg is short. Use the hover-then-slow-descent above.
* **A held object's `grasp_point` rises with it.** It tracks the object's link 1,
  not the table, so re-reading `state()` after the lift gives you a z that is
  already `3.5*u` higher. Adding `3.5*u` to *that* overshoots: on PegTransfer it
  produced z = 3.888 against a reachable ceiling of about 3.725, and the arm
  stalled at the limit for the remaining 21 steps (seed 4, the one failure in
  10). **Read `grasp_point` once, before the grasp, and carry that number.**

## 4. Transport

Lift straight up first, translate at that height, then descend vertically:

```python
high = g[2] + 3.5*u          # g is the PRE-grasp reading; do not re-read
robo.move_to([g[0], g[1], high], gripper=-1.0)                 # lift
dx, dy, dz = robo.state().place_point or robo.state().desired_goal
robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8*u)     # translate high
robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4*u)       # descend
robo.set_gripper(False, steps=4)                               # release
```

Moving diagonally from the grasp point straight to the goal drags the object
through the tool shaft and the tray; the tip stalls, the servo spends its whole
`max_steps` budget, and the object is left behind. The three-leg route above is
what the simulator's own oracle does.

### `place_point` — when the goal is a fixture, not the object

`state().place_point` is where the object has to end up. On NeedlePick and
GauzeRetrieve it equals `desired_goal`. On **PegTransfer it does not**: there the
goal is the target *peg*, while the success test reads the block's link 1, so the
two differ by a constant `link1 - base` offset of 0.025 world units — exactly the
success tolerance. Aiming at `desired_goal` misses every time (measured 0/10).

Whenever `place_point` differs from `desired_goal` in x/y, the goal is a fixture
and the object has to **settle onto it**: skip the final descend and release at
transport height, letting it drop the last 3-4 units on its own. Descending onto
the peg knocks the block off (0/10); releasing above it works (10/10, 34-47
steps). Use `set_gripper(False, steps=6)` there so the fall can settle.

Release at the end. Success is judged on the **object**, not on the tool, and a
released object stays where it was put; one still pinched between the jaws can
be judged on the tool's residual error.

## 5. `move_to` semantics you need to rely on

* It is closed-loop: it iterates until `|target - tip| <= tol` (default
  `0.02 * 0.01 * world_scale` = 0.001, one millimetre) or `max_steps` runs out.
  The return value `Move` has `reached`, `final_dist`, `final_xyz`,
  `steps_used`. **Check `reached`** when the exact position matters; if it is
  `False`, the servo ran out of iterations (usually it was blocked by the
  object).
* `tol` can be loosened to save steps on long free-space legs and should be left
  alone for the final approach.
* `target_yaw` turns the tool about its own shaft at up to **30° per step**
  (0.52 rad, measured). The servo takes the shortest way round, values beyond
  ±pi are wrapped for you, and it stops inside 2°. It runs **at the same time as
  the position servo**, so the step cost is `max(position steps, yaw steps)` —
  not the sum.
* **At some arm poses the tool cannot be turned at all.** The simulator's
  inverse kinematics then solves position only, and the yaw makes no progress.
  `move_to` detects that after 3 steps and returns with `yaw_reached=False`
  rather than burning the budget. Do not retry a rotation that came back
  `yaw_reached=False`: the pose, not your code, is the problem. Move somewhere
  else and turn there, or accept the orientation you have.
* Once the task succeeds, **every further motion call raises
  `EpisodeFinished`**, which derives from `BaseException` and is not caught by
  `except Exception`. Let it propagate, or catch it and return — the episode is
  already won.
* `move_to` is refused (`ToolError`) before the episode starts and after it ends.

## 6. Reading `state()` — which number means what

* `achieved_goal` / `desired_goal` / `goal_dist`: the task's own success metric.
  On NeedlePick and GauzeRetrieve `achieved_goal` is the object's grasp link, so
  it differs from `grasp_point` by only the tool offset — do not use it as a
  grasp target if `grasp_point` is available.
* `success` / `terminated`: the simulator's predicate fired. Sticky.
* `steps_left` reaching 0 is a **failure**, not a draw.
* `tip_euler[2]` is the tool yaw. Compare it with `object_yaw` to confirm the
  jaws straddle the object. Roll and pitch are fixed by the mount.
* `holding` is the only trustworthy "I have it" signal, and only after a lift.

## 7. What a good program looks like here

1. Read `state()` once, compute `u`, `grasp_point`, `desired_goal`, and write
   down the step cost of the plan before issuing any call.
2. If `grasp_point` is `None` the task is pure reaching: one or two `move_to`
   calls at the goal, nothing else.
3. Otherwise: hover + turn → slow descent → close → **lift and verify
   `state().holding`** → high translate → descend → release. If
   `place_point` differs from `desired_goal` in x/y, replace the last two steps
   with "release at transport height" (see §4).
4. If `holding` is `False` after the lift, the grasp missed. You have the
   budget for **one** retry on NeedlePick (reopen, hover back over
   `grasp_point`, descend, close again) — and on GauzeRetrieve only if at least
   20 steps remain.
5. `print()` a line per phase. The episode log is all you will see afterwards.