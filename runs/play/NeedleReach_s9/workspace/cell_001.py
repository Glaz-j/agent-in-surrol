s = robo.state()
print("task:", robo.task)
print(s)
u = 0.01 * s.world_scale
print("u =", u, "grasp_point:", s.grasp_point, "desired_goal:", s.desired_goal)
print("done:", robo.done)