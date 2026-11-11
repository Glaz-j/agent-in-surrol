s = robo.state()
print('transport', robo.move_to([s.desired_goal[0], s.desired_goal[1], s.tip_pos[2]], gripper=-1, step_clip=0.02, max_steps=9))
print(robo.state())