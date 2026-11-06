s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); goal=np.array(s.desired_goal)
yaw=s.object_yaw+math.pi
print('hover',robo.move_to(g+[0,0,2.5*u],gripper=1,target_yaw=yaw,step_clip=0.8*u,max_steps=12))
print('descend',robo.move_to(g,gripper=1,target_yaw=yaw,step_clip=0.3*u,max_steps=12))
print('close',robo.set_gripper(True,steps=4))