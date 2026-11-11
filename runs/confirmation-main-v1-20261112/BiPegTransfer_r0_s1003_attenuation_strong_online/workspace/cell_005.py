print(robo.move_to(robo.state(1).grasp_point,1,arm=1,step_clip=.015,max_steps=2))
print(robo.set_gripper(True,arm=1,steps=3))
print(robo.move_to([g1[0],-.25,high],-1,arm=1,step_clip=.04,max_steps=4))
print(robo.state(1))