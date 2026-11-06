p=robo.state(0).place_point
print('deliver',robo.move_to([p[0],p[1],high],-1,arm=0,step_clip=.035,max_steps=10)); print(robo.state(0))
if not robo.done: print('release',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))