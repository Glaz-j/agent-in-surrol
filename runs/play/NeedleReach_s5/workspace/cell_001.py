s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "n_arms:", robo.n_arms)
print("start step", s.step, "tip", s.tip_pos, "goal", s.desired_goal, "grasp_point", s.grasp_point)
print("goal_dist", s.goal_dist, "steps_left", s.steps_left, "world_scale", s.world_scale, "u", u)