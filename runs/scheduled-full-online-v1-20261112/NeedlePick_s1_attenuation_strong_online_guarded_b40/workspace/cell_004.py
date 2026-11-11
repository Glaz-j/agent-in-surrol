s = robo.state()
target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
print(robo.move_to(target.tolist(), gripper=-1, step_clip=0.02, max_steps=5))
print(robo.state())