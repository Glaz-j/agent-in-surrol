print(robo.move_to(g1,1,arm=1,target_yaw=s1.object_yaw,step_clip=.5*u,max_steps=5))
print(robo.set_gripper(True,arm=1,steps=3))
print(robo.move_to([g1[0],g1[1],carry_z],-1,arm=1,step_clip=.7*u,max_steps=5))
print(robo.state(1))