g1=robo.state(1).grasp_point
print(robo.move_to(g1,1,arm=1,step_clip=.4*u,max_steps=5))
print(robo.set_gripper(True,arm=1,steps=4))
print(robo.set_gripper(False,arm=0,steps=2))
print(robo.state(1))