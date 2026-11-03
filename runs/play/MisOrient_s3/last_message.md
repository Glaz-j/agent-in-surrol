Done — the MisOrient task is complete.

**What happened:**
- Initial state: roll = 0.975°, misorientation = −1.653° (−0.02885 rad), mode = "roll"
- Calibration probe: `roll_by(6.0)` measured slope = −0.9993 (d_mis/d_roll), confirming the expected −1 relationship
- Solved target roll: −0.680°
- `roll_to(-0.680°)` converged in 3 steps; final misorientation = −0.0032 rad, well under the 0.01 rad threshold
- **Terminated = True, success = True**, total 6 of 50 simulator steps used.