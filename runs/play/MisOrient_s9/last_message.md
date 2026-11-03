The MisOrient task succeeded on the first attempt.

**What I did:**
1. Read state: roll = −32.955°, misorientation = 34.875° (0.6087 rad), mode `"roll"`.
2. Ran a calibration probe `roll_by(6°)`: misorientation went from 34.875° to 28.917°, giving slope = −0.9993 (confirming the ~−1 relationship).
3. Solved for the roll angle that zeroes misorientation: **1.94°**, then `roll_to(1.94°)`.
4. The task's success predicate fired during the servo at 14 of 50 steps: final misorientation = **0.093° (0.0016 rad)**, far inside the 0.01 rad tolerance.