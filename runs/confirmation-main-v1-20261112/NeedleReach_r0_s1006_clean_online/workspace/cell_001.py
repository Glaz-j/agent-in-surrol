s = robo.state()
print(s)
g = np.array(s.desired_goal)
u = 0.01*s.world_scale
print(robo.move_to((g + [0,0,1.5*u]).tolist(), gripper=1, step_clip=u, max_steps=15))
if not robo.done:
    print(robo.move_to(g.tolist(), gripper=1, step_clip=0.4*u, max_steps=10))
print(robo.state())