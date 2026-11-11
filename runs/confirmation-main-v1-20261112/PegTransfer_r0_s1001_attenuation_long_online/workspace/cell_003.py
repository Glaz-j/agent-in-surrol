print(robo.set_gripper(True,steps=4))
print(robo.move_to([g[0],g[1],high],-1,step_clip=0.035,max_steps=7))
print(robo.state())