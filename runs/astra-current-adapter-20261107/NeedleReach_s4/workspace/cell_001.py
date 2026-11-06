s = robo.state()
print(robo.task, s)
u = 0.01*s.world_scale
g = np.array(s.desired_goal)
hover = g + np.array([0,0,1.0*u])
r = robo.move_to(hover.tolist(), gripper=1.0, step_clip=u, max_steps=20)
print('hover', r)
if not robo.done and not r.truncated:
    r = robo.move_to(g.tolist(), gripper=1.0, step_clip=0.4*u, max_steps=12)
    print('goal', r)
print(robo.state())