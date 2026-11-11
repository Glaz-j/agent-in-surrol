print('Transport', robo.move_to([p[0],p[1],high], gripper=-1, step_clip=0.4*u, max_steps=7))
print(robo.state())