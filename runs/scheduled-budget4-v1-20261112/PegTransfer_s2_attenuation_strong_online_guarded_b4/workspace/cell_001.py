s = robo.state()
g = np.array(s.grasp_point)
u = 0.01*s.world_scale
high = g[2]+3.5*u
place = np.array(s.place_point)
print('Initial',s)
print('hover',robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=1.0*u,max_steps=15))
print('descend',robo.move_to(g.tolist(),gripper=1,target_yaw=s.object_yaw,step_clip=0.3*u,max_steps=11))
print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],high],gripper=-1, max_steps=11))
print('Post lift',robo.state())