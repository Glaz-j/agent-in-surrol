print('Close retry', robo.set_gripper(True, steps=3))
print('Lift retry', robo.move_to([g[0],g[1],g[2]+0.10], gripper=-1, step_clip=0.05, max_steps=3))
print(robo.state())