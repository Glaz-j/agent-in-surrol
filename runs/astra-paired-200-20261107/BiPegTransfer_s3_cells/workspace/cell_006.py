p1=np.array(robo.state(1).tip_pos);p1[2]=3.725
print('donor retreat up',robo.move_to(p1,1,arm=1,step_clip=.035,max_steps=3))
p=robo.state(0).place_point
print('deliver',robo.move_to([p[0],p[1],high],-1,arm=0,step_clip=.035,max_steps=5))
print(robo.state(0))
print('drop onto peg',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))