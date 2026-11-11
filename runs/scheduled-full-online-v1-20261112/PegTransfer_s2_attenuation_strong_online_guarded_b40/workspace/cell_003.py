print('lift', robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.02, max_steps=10))
print(robo.state())