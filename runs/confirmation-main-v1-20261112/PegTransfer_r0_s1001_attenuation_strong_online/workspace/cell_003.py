print('lift',robo.move_to([g[0],g[1],high],gripper=-1,step_clip=.4*u,max_steps=11))
print(robo.state())