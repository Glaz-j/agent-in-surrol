print(robo.move_to(robo.state(0).grasp_point,1,arm=0,step_clip=.5*u,max_steps=2))
print(robo.set_gripper(True,arm=0,steps=2))
print(robo.set_gripper(False,arm=1,steps=1))
print(robo.state(0))