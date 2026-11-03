Task complete.

- **Task:** MisOrient (seed 7) — roll the endoscope until the view is unrotated.
- **Approach:** One calibration probe (`roll_by(+6°)`) measured the roll→misorientation slope at **−0.9993**, then one interpolated `roll_to(6.76°)`.
- **Result:** Misorientation went from −0.2328 rad to **−0.0041 rad** (inside the 0.01 rad success radius); the predicate fired at **step 10 of 50** with `success=True`, `terminated=True`.