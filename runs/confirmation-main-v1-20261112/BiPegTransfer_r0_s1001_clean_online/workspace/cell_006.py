r1=np.array(robo.state(1).tip_pos); r1[2]=3.725
print('giver retreat',robo.move_to(r1,1,arm=1,step_clip=.025,max_steps=3))
p=robo.state(0).place_point
print('delivery',robo.move_to([p[0],p[1],high],-1,arm=0,step_clip=.035,max_steps=5))
print(robo.state(0))
print('release',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))