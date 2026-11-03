Task complete.

- **Task**: NeedleReach (pure reaching — `grasp_point` was `None`, so no grasp needed)
- **Plan**: hover 2.5 units above the goal, then descend onto it
- **Result**: hover converged in 7 steps; the descent triggered the success predicate at step 13 (goal_dist 0.0059 < 5 mm), with 37 steps left
- **Status**: success (`robo.done = True`, episode terminated)