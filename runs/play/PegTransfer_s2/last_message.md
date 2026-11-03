Done. PegTransfer completed successfully in 35 of the 50 allotted simulator steps.

**What worked:**
1. **Hover + yaw align (10 steps):** targeted `object_yaw + π` (the equivalent grasp orientation, only 0.77 rad away instead of 2.37), so the jaws straddled the block.
2. **Slow descent (7 steps):** to `grasp_point` at 0.4·u per step, stopping within 0.1 mm.
3. **Close (4 steps):** jaw stopped at 0.138 rad (blocked by the block), then a 3.5·u lift with `gripper=-1` created the constraint — `holding=True` confirmed.
4. **Carry (8 steps):** to the goal's x/y at transport height, tracking the live tip–object offset.
5. **Release above the peg (1 step to fire):** the block settled at (2.7002, 0.0650, 3.5210), giving `goal_dist = 0.0195 < 0.025` — the fixture goal was handled by dropping from carry height rather than descending onto the peg.