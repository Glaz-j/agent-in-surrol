print('giver open',robo.set_gripper(False,arm=1,steps=2))
print('giver retreat',robo.move_to([g1[0],handoff_y,3.725],1,arm=1,step_clip=.035,max_steps=3))
print(robo.state(0)); print(robo.state(1))