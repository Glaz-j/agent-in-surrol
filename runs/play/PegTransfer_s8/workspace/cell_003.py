s = robo.state(); u = 0.01*s.world_scale
pp = s.place_point
carry = [pp[0], pp[1], s.tip_pos[2]]   # keep the transport height
print("carry to", [round(v,4) for v in carry], "from", [round(v,4) for v in s.tip_pos])
r4 = robo.move_to(carry, -1.0, step_clip=0.8*u)
s = robo.state()
print("carry: reached", r4.reached, "dist", round(r4.final_dist,4), "steps", r4.steps_used, "| holding", s.holding, "step", s.step, "left", s.steps_left)
print("  tip", [round(v,4) for v in s.tip_pos], "object", s.object_pos, "goal_dist", round(s.goal_dist,4), "terminated", s.terminated)
rel = robo.set_gripper(False, steps=6)
s = robo.state()
print("release: steps", rel.steps_used, "| holding", s.holding, "| goal_dist", round(s.goal_dist,4), "| success", s.success, "terminated", s.terminated, "| step", s.step, "left", s.steps_left)
print("  object", s.object_pos, "achieved", s.achieved_goal, "desired", s.desired_goal)