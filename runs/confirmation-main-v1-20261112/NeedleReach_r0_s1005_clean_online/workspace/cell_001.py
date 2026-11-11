s = robo.state()
print(s)
u = 0.01*s.world_scale
goal = list(s.desired_goal)
print(robo.move_to([goal[0], goal[1], goal[2]+0.06], gripper=1, step_clip=u, max_steps=15))