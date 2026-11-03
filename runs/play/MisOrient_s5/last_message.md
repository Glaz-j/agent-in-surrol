Task complete.

**What happened:**
1. **State read** — mode `roll`, roll joint at 37.675°, misorientation -0.5617 rad (-32.19°), 50 steps available.
2. **Calibration probe** — `roll_by(+6°)` measured the roll→misorientation slope as **-0.9993** (essentially the ideal -1), confirming the linear relation and that a positive roll change lowers misorientation.
3. **Extrapolation** — `target_roll = 43.637° - (-38.15°)/0.9993 = 5.47°`, the joint angle that interpolates `misorientation == 0`.
4. **Servo** — `roll_to(5.4674°)` took 14 steps; the success predicate fired at **step 17 of 50** with `misorientation = -0.0031 rad` (well inside the 0.01 rad radius).

Total cost: 3 tool calls, 17 simulator steps, no wasted motion.