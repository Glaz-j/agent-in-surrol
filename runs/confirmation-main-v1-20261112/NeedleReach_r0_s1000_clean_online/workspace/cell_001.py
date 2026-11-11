s = robo.state()
print(s)
u = 0.01*s.world_scale
g = np.array(s.desired_goal)
print(robo.move_to([g[0], g[1], g[2]+0.05], gripper=1.0, step_clip=u, max_steps=15))