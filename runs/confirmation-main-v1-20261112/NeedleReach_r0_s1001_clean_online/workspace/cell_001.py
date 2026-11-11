s = robo.state()
print(s)
print(robo.move_to(s.desired_goal, gripper=1.0, step_clip=0.04, max_steps=15))