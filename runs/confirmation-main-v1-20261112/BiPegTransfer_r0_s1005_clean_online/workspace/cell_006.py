print('donor release',robo.set_gripper(False,arm=1,steps=2))
print('donor retreat',robo.move_to([g1[0],-.02,3.724],1,arm=1,step_clip=.035,max_steps=3))
print(robo.state(0));print(robo.state(1))