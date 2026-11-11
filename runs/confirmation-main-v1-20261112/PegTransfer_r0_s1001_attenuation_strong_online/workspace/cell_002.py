print('descend',robo.move_to(g.tolist(),gripper=1,target_yaw=yaw,step_clip=.4*u,max_steps=9))
print('close',robo.set_gripper(True,steps=4))
print(robo.state())