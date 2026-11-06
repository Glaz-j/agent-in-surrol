print('Descend', robo.move_to(g.tolist(), gripper=1, step_clip=.3*u, max_steps=12))
print('Close', robo.set_gripper(True, steps=4))
high = g[2] + 3.5*u
print('Lift', robo.move_to([g[0],g[1],high], gripper=-1, max_steps=12))
print(robo.state())