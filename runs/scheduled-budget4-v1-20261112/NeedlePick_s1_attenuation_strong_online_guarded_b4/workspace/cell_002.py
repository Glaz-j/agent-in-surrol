s = robo.state()
target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
print('Place tracked needle point at goal:', robo.move_to(target, gripper=-1, step_clip=0.02, max_steps=8))
print(robo.state())