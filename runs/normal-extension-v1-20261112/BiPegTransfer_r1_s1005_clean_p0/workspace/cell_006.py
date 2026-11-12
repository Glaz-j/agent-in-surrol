print(robo.set_gripper(False,arm=1,steps=2))
print(robo.move_to([2.65278,-.02519,3.725],1,arm=1,step_clip=.035,max_steps=3))
print(robo.state(0));print(robo.state(1))