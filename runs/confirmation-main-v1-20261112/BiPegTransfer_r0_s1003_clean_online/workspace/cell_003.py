print(robo.move_to(g1.tolist(),1,arm=1,step_clip=.5*u,max_steps=5))
print(robo.set_gripper(True,arm=1,steps=3))
print(robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.7*u,max_steps=5))
print(robo.state(1))