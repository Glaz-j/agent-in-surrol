s = robo.state()
tip = np.array(s.tip_pos, float)
ach = np.array(s.achieved_goal, float)
des = np.array(s.desired_goal, float)
tgt = tip + (des - ach)
print("tip", np.round(tip,5), "achieved", np.round(ach,5), "target_tip", np.round(tgt,5))
if not robo.done:
    m4 = robo.move_to([float(tgt[0]), float(tgt[1]), float(tip[2])], gripper=-1.0, step_clip=0.8*u, max_steps=8)
    print("LATERAL reached", m4.reached, "steps", m4.steps_used, "dist", round(m4.final_dist,5), "term", m4.terminated)
if not robo.done:
    m5 = robo.move_to([float(v) for v in tgt], gripper=-1.0, step_clip=0.4*u, max_steps=10)
    print("FINAL reached", m5.reached, "steps", m5.steps_used, "dist", round(m5.final_dist,5), "term", m5.terminated)
s = robo.state()
print("NOW goal_dist", round(s.goal_dist,5), "holding", s.holding, "terminated", s.terminated,
      "steps_left", s.steps_left, "tip", np.round(s.tip_pos,5), "achieved", np.round(s.achieved_goal,5))