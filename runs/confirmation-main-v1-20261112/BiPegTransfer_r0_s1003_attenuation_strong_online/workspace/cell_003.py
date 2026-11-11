print(robo.move_to(g1,1,arm=1,step_clip=.025,max_steps=5))
print(robo.set_gripper(True,arm=1,steps=3))
print(robo.state(1))