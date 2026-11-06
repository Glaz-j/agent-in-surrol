s = robo.state()
print(robo.task, s)
goal = np.array(s.desired_goal)
hover = goal.copy(); hover[2] += 0.05
r = robo.move_to(hover.tolist(), gripper=1.0, step_clip=0.05, max_steps=15)
print('hover', r)
if not robo.done:
    r = robo.move_to(goal.tolist(), gripper=1.0, step_clip=0.02, max_steps=10)
    print('reach', r)
print('final', robo.state())