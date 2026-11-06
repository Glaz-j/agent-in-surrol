goal = np.array(s.desired_goal)
hover = goal + np.array([0, 0, 0.10])
print('Hover:', robo.move_to(hover.tolist(), gripper=1, step_clip=0.05, max_steps=15))
if not robo.done:
    print('Reach:', robo.move_to(goal.tolist(), gripper=1, step_clip=0.025, max_steps=10))
print(robo.state())