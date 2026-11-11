print(robo.move_to(g.tolist(),1,target_yaw=yaw+math.pi,step_clip=0.3*u,max_steps=9))
print(robo.set_gripper(True,steps=4))