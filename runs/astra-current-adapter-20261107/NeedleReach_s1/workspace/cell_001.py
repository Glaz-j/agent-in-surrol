s = robo.state()
print(robo.task, s)
u = 0.01*s.world_scale
g = np.array(s.desired_goal)
h = g.copy(); h[2] += 1.0*u
r = robo.move_to(h.tolist(), gripper=1.0, step_clip=u, max_steps=16)
print('hover', r)
if not robo.done and not r.truncated:
    r = robo.move_to(g.tolist(), gripper=1.0, step_clip=0.4*u, max_steps=10)
    print('reach', r)
print('final', robo.state())