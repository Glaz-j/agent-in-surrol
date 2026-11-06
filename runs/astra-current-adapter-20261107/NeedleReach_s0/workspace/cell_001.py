s = robo.state()
print(robo.task, s)
g = np.array(s.desired_goal)
hover = g + np.array([0,0,0.075])
r = robo.move_to(hover.tolist(), gripper=1, step_clip=0.05, max_steps=15)
print('hover', r)
if not robo.done and not r.truncated:
    print('goal', robo.move_to(g.tolist(), gripper=1, step_clip=0.025, max_steps=10))
print('final', robo.state())