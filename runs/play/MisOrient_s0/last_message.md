Task succeeded.

**MisOrient (seed 0)** — 7 of 50 steps used:
1. **Probe:** rolled +6° (4.04° → 10.00°), measuring misorientation −0.0820 → −0.1859 rad. Slope = −5.958°/5.962° = **−0.9993** (as expected, ≈ −1).
2. **Extrapolate:** solved for roll = 10.00° − (−10.66°)/(−0.9993) ≈ **−0.66°**.
3. **Servo:** `roll_to(−0.66°)` converged; misorientation settled at **−0.0036 rad**, well inside the 0.01 rad tolerance → `terminated=True`.