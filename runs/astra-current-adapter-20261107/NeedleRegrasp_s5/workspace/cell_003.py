g1=np.array(robo.state(1).grasp_point)
print(robo.move_to((g1+[0,0,.16*u]).tolist(),1,arm=1,step_clip=.5*u,max_steps=4))
print(robo.move_to(g1.tolist(),1,arm=1,step_clip=.3*u,max_steps=3))
print(robo.set_gripper(True,arm=1,steps=4))
print(robo.set_gripper(False,arm=0,steps=2))
retreat=np.array(robo.state(0).tip_pos)+[-.08,0,0]
print(robo.move_to(retreat.tolist(),1,arm=0,step_clip=.5*u,max_steps=5))
print(robo.state(1))