s = robo.state()
print("task:", robo.task, "n_arms:", robo.n_arms, "world_scale:", s.world_scale)
print("state:", s)
u = 0.01 * s.world_scale
dg = s.desired_goal
print("u:", u, "desired_goal:", dg, "grasp_point:", s.grasp_point, "goal_dist:", s.goal_dist, "steps_left:", s.steps_left)
hover = [dg[0], dg[1], dg[2] + 2.5 * u]
m1 = robo.move_to(hover, gripper=1.0, step_clip=1.0 * u)
print("hover:", m1)
m2 = robo.move_to(list(dg), gripper=1.0, step_clip=0.5 * u)
print("descend:", m2)
print("after:", robo.state())