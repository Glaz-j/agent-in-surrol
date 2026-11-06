s = robo.state()
print(robo.task, s)
g = np.array(s.desired_goal)
u = 0.01*s.world_scale
hover = g + [0,0,1.5*u]
r = robo.move_to(hover.tolist(), gripper=1.0, step_clip=u, max_steps=15)
print('hover', r)
if not robo.done and not r.truncated:
    print('goal', robo.move_to(g.tolist(), gripper=1.0, step_clip=0.4*u, max_steps=12))
print('final', robo.state())