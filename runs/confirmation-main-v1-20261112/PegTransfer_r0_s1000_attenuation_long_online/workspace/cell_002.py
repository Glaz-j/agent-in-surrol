print(robo.move_to(g.tolist(),gripper=1,target_yaw=yaw,step_clip=0.025,max_steps=7))
print(robo.set_gripper(True,steps=4))
print(robo.state())