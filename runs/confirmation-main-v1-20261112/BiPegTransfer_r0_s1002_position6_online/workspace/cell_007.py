p=robo.state(0).place_point
print('delivery',robo.move_to([p[0],p[1],3.685],-1,arm=0,step_clip=.035,max_steps=4))
print('drop',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))