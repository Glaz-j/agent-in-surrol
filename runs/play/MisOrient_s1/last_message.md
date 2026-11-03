Done. The MisOrient task succeeded in 8 of 50 steps:

1. **Read state**: roll = −17.79°, misorientation = 0.3299 rad (18.9°) — the unknown offset between the two.
2. **Probe**: `roll_by(6.0)` measured the slope d(mis)/d(roll) ≈ −0.999 (≈ −1, as expected for a pure roll joint).
3. **Extrapolate**: target roll = 1.124°.
4. **Settle**: `roll_to(1.124°)` — the success predicate fired 5 steps in, leaving |misorientation| = 0.0027 rad (0.156°), comfortably under the 0.01 rad threshold.