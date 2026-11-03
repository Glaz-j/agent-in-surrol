g0 = robo.set_gripper(False, arm=0, steps=3)
s1 = robo.state(1); s0 = robo.state(0)
print("open arm0 result:", g0)
print("after open: holding0", s0.holding, "holding1", s1.holding, "jaw0", s0.jaw_opening, "jaw1", s1.jaw_opening,
      "ach", s1.achieved_goal, "tip1", s1.tip_pos, "steps_left", s1.steps_left)
# small lift with psm2 to let the grasp constraint latch
t = np.array(s1.tip_pos) + np.array([0.0, 0.0, 0.015])
r = robo.move_to(list(t), -1.0, arm=1, step_clip=0.02, max_steps=4)
print("lift:", r)
s1 = robo.state(1)
print("after lift: holding1", s1.holding, "ach", s1.achieved_goal, "tip1", s1.tip_pos,
      "goal_dist", s1.goal_dist, "steps_left", s1.steps_left, "done", robo.done)