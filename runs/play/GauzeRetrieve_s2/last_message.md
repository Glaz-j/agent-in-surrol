Done. **GauzeRetrieve solved — success at step 34 of 50.**

What happened:
1. **Approach & grasp:** Hovered 2.5·u above `grasp_point` with jaws open (8 steps), descended slowly to the exact grasp point (7 steps), closed for 4 steps — jaws blocked at 0.221 rad (object between them, not air).
2. **Lift:** Raised 3.5·u with `gripper=-1`; the grasp constraint latched and `state().holding` became `True`.
3. **Carry:** Used the live rigid offset `achieved_goal − tip_pos` to correct the target so the *tracked gauze link* (not the tip) would land on `desired_goal`, and carried it at 0.7·u/step.
4. **Result:** Success predicate fired mid-carry at step 34: `goal_dist = 0.0022`, against 0.37265 initially, with 16 steps unused.