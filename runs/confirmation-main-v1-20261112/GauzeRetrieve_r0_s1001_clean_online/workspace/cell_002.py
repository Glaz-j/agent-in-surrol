print('descend',robo.move_to(g.tolist(),gripper=1,step_clip=0.3*u,max_steps=11))
print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],g[2]+3.5*u],gripper=-1,max_steps=12))
print(robo.state())