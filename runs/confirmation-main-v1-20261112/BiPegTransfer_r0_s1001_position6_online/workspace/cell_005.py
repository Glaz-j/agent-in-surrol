g0=robo.state(0).grasp_point
print(robo.move_to(g0,1,arm=0,step_clip=.02,max_steps=4))
print(robo.set_gripper(True,arm=0,steps=3))
print(robo.set_gripper(False,arm=1,steps=2))
print(robo.state(0)); print(robo.state(1))