# Operating knowledge: SurRoL dual PSM (two patient-side manipulators)

Read `surrol.md` first — units, the two-phase grasp and `move_to` semantics are
identical here. This document only covers what changes when there are **two
arms**: `NeedleRegrasp` (pitch mode) and `BiPegTransfer` (yaw mode).

Everything below was measured against the official oracle on the same seeds.

## 1. One action drives both arms

`state(arm)`, `move_to(..., arm=)`, `set_gripper(..., arm=)` take `arm=0`
(psm1, the `+y` side) or `arm=1` (psm2, the `-y` side). A single simulator step
sends a 10-dim action: the first 5 numbers to psm1, the last 5 to psm2. So a
step you "spend" on one arm is spent for both — free arms should do something
useful. `move_to_both(xyz0, grip0, xyz1, grip1, ...)` moves both at once and
ends when **both** are there; use it for the long traversals, there is no
budget for serialising them.

`gripper0/1` are **not optional** in `move_to_both`: there is no "do not touch"
value. `+1` means *open and release*, so passing `+1` for an arm that is
holding something drops it.

## 2. Only one arm can be attached to the object at a time

The simulator keeps a single `_activated` index and a single rigid constraint.

* `_activate(i)` is a no-op unless no arm is currently activated.
* Closing an empty jaw on the object only *sets a flag*; the rigid constraint
  that makes `holding` true is created on the next step, and only if the
  object is above `goal.z + 0.01 * world_scale`.
* The constraint is dropped as soon as **either** jaw link loses contact with
  the object — grabbing the object away from the other arm will silently
  release it.

Consequences, in order of importance:

1. **Close the new jaw first, open the old one second.** The reverse order
   never activates the new arm and the object falls.
2. **The new jaw must straddle the object**, i.e. both finger links must have
   contact points. A jaw that touches on one side only never activates, and
   the failure is silent — `holding` just stays `False` and the object drops
   when the other arm lets go.
3. Lifting is what turns "touching" into "holding". Do not treat
   `holding == False` right after closing as an error.

## 3. Align the jaw yaw with the object before closing (biggest single lever)

The tool's jaws open across one axis. If the object is a bar rotated by 30°
and the jaws are not rotated to match, the fingers close on a corner and the
object **slides 1–4 cm inside the grip** under any lateral motion.

`state(arm).object_yaw` is the yaw of *that arm's grasp link*. Pass it:

```python
robo.move_to(point, +1, arm=1, target_yaw=robo.state(1).object_yaw)
robo.set_gripper(True, arm=1, steps=3)
```

Measured on `BiPegTransfer`: without `target_yaw` **0/10**, with it **7/10**,
everything else unchanged. Do the rotation during a free-space traversal
(while the arm is far from the object), not during the final descent.

## 4. Workspace boundaries — plan the handoff around them

Each arm's tip cannot cross the midline far:

| arm | reachable `y` (world) | note |
|---|---|---|
| psm1 | `0.00 … 0.25` | measured limit `y = -0.02` including the tip offset |
| psm2 | `-0.25 … 0.00` | |
| both | `z <= 3.725` | `0.745 * world_scale` |

A `move_to` target outside these is not clamped — the arm pushes against its
limit and burns the whole `max_steps` without reaching. If a target is
unreachable, cap it yourself; a wrong-but-reachable target is much cheaper.

The source peg of `BiPegTransfer` sits at `y ≈ -0.23` (inside psm2 only) and
the goal peg at `y > 0` (inside psm1 only). That is the whole point of the
task: **the object has to be handed over at the midline**, at `y ≈ 0`.

## 5. Speed

Lateral motion is what makes a held object slide. Vertical motion is safe.

| situation | `step_clip` |
|---|---|
| free-space travel (nothing held) | `1.0 * unit` |
| approach descent onto an object | `0.5 * unit` |
| final grasp descent | `0.3–0.4 * unit` |
| carrying a held object | `0.7 * unit` |
| `NeedleRegrasp` (a needle in the jaws) | `0.5 * unit` |

## 6. `NeedleRegrasp` recipe (measured 59/60; official oracle 18/20)

psm1 starts already holding one end of the needle; psm2 is empty. The handoff
line is `y = 0`: psm1 drags the needle until `link2.y = +span/2`, psm2 grips
the other end at `-span/2`.

* pitch mode: `action[3]` is the tool **pitch**; pass `target_pitch=`, never
  `target_yaw=`. The official waypoints use -30°.
* psm2 must approach **from above** (`+0.16 * unit`) and then descend: a
  lateral insert pushes the needle ~1 cm and the jaws close on air.
* psm2's grasp point needs a **small** x offset (`+0.0008 * world_scale`).
  With `+0.002` the needle rests against a single finger, `_activate` never
  fires, and the handoff fails silently.
* after psm2 closes, psm1 must retreat **along -x only**. Retreating `+z`
  sweeps the shaft across the needle and throws it half a metre; retreating
  `+y` drags the needle out of psm2's jaws.

## 7. `BiPegTransfer` recipe (measured 39/40; official oracle 18/20)

A 4.3 cm bar on the source peg has to end on the goal peg. Six phases:

1. **Both arms travel at once.** psm1 → the handoff hover point
   (`link1` after the carry, `+0.043 * world_scale` up), rot to
   `state(0).object_yaw`; psm2 → directly above the bar, rot to
   `state(1).object_yaw`.
2. psm2 descends vertically (`0.5 * unit`) and closes for 3 steps.
3. psm2 lifts `3.0 * unit`. That is the tip-space equivalent of the official
   `0.043 * SCALING` (EEF space) — it clears `goal.z + 0.01 * S`, which is
   what makes the constraint appear.
4. psm2 carries the bar to the midline at `0.7 * unit`. The bar **slides in
   the grip by 1–4 cm**, so read `state(0).grasp_point` again afterwards and
   correct once; do not trust an offset computed at reset.
5. psm1 moves laterally **at hover height** to the bar's *current* position,
   then descends vertically onto it and closes. Never move psm1 laterally at
   the bar's height — the open jaws shove the bar out of psm2's grip.
6. psm2 releases and retreats **upward**, then psm1 carries the bar to
   `place_point` and opens.

Two failure modes worth memorising:

* psm1 lateral at bar height → bar pushed out of psm2 → it drops.
* psm2 retreats **downward** → the open jaws sit at the bar's height and
  psm1 drags the bar across them: delivery lands 5–30 cm off. Upward is the
  only direction that works.

`place_point` for this task adds `link1 - base` to `desired_goal`, because
success is measured on the bar's `link1`, not on the peg. Drop the bar from
carry height — lowering it onto the peg knocks it off.

## 8. What a good bimanual program looks like

```
1. read state(0) and state(1) once; freeze the numbers you need
2. move_to_both(...)            # both arms travel together, yaw aligned
3. descend / close / lift       # the grasp, on the arm that can reach
4. carry + re-read grasp_point  # the object slides; correct with live data
5. move_to_both(...)            # the other arm arrives at hover height
6. descend / close (new arm), then open (old arm)   # in that order, always
7. retreat the old arm upward, deliver with place_point, open
```

Budget: 50 steps. The measured experts use 33–39 (`NeedleRegrasp`) and
35–50 (`BiPegTransfer`). Anything above `1.0 * unit` per step while holding
something costs accuracy, not just time.