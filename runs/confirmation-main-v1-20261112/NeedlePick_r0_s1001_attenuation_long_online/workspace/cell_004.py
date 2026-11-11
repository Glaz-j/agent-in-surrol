print(robo.set_gripper(True,steps=3))
print(robo.move_to([g[0],g[1],high],gripper=-1,step_clip=0.8*u,max_steps=5))
print(robo.state())