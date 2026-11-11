s = robo.state()
print(s)
g = np.array(s.desired_goal)
print(robo.move_to((g + [0,0,0.10]).tolist(), gripper=1.0, step_clip=0.05, max_steps=15))