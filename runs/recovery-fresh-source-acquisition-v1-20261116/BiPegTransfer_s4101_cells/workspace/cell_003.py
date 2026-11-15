print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.025,max_steps=6))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to((g1+np.array([0,0,.15])).tolist(),-1,arm=1,step_clip=.025,max_steps=7))
print(robo.state(1))