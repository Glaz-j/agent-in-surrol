s = robo.state()
print(s)
g = np.array(s.desired_goal)
u = 0.01 * s.world_scale
print(robo.move_to([g[0], g[1], g[2] + 1 * u], gripper=1, step_clip=min(0.01 * robo.world_scale, 1 * u * 1.3), max_steps=15))