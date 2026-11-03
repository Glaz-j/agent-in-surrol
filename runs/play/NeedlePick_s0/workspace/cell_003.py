s = robo.state()
off = [s.tip_pos[i] - s.achieved_goal[i] for i in range(3)]
tgt = [s.desired_goal[i] + off[i] for i in range(3)]
print("offset", [round(v,4) for v in off], "target", [round(v,4) for v in tgt], "step", s.step)
m4 = robo.move_to(tgt, gripper=-1.0, step_clip=0.7*u, max_steps=8)
print("carry -> reached", m4.reached, "dist", round(m4.final_dist,5), "steps", m4.steps_used, "term", m4.terminated)
s2 = robo.state()
print("goal_dist", round(s2.goal_dist,5), "achieved", tuple(round(v,4) for v in s2.achieved_goal),
      "tip", tuple(round(v,4) for v in s2.tip_pos), "left", s2.steps_left,
      "holding", s2.holding, "success", s2.success, "terminated", s2.terminated)