p1=robo.state(1).tip_pos
print(robo.move_to([p1[0],p1[1],3.725],1,arm=1,step_clip=.025,max_steps=3))
s=robo.state(0); dest=s.place_point
print(robo.move_to([dest[0],dest[1],s.tip_pos[2]],-1,arm=0,step_clip=.035,max_steps=5))
print(robo.state(0))
print(robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))