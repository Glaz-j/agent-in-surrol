s = robo.state()
print(s)
g = np.array(s.desired_goal)
hover = g.copy(); hover[2] += 0.10
print(robo.move_to(hover.tolist(), gripper=1, step_clip=0.05, max_steps=15))