print('giver open',robo.set_gripper(False,arm=1,steps=2))
print('giver retreat',robo.move_to([2.80796,-.02017,3.725],1,arm=1,step_clip=.05,max_steps=2))
print(robo.state(0));print(robo.state(1))