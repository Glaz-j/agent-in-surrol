s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
p = list(s.place_point)
high = g[2] + 3.5*u
r = robo.move_to([g[0], g[1], g[2]+2.5*u], gripper=1, target_yaw=s.object_yaw, step_clip=u, max_steps=15)