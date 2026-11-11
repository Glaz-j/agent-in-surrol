print('clear released block',robo.move_to([2.608, .2385,3.724],1,arm=0,step_clip=.05,max_steps=1))
print(robo.state(0))
if not robo.done:
 print('settle',robo.set_gripper(False,arm=0,steps=4))
 print(robo.state(0))