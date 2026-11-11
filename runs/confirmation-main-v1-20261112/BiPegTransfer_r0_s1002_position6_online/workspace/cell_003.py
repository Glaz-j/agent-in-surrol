print('descend',robo.move_to(g1,1,arm=1,step_clip=.025,max_steps=4))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to(g1+[0,0,.15],-1,arm=1,step_clip=.035,max_steps=5))
print(robo.state(1))