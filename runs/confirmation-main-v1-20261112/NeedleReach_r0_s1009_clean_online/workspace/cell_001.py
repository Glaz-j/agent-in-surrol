s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.desired_goal)
hover = g + np.array([0,0,2*u])
print(robo.move_to(hover.tolist(), gripper=1, step_clip=u, max_steps=15))