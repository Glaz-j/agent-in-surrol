s = robo.state()
print(s)
g = s.desired_goal
u = 0.01*s.world_scale
print(robo.move_to([g[0], g[1], g[2]+1.0*u], gripper=1.0, step_clip=u, max_steps=15))