s = robo.state()
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
place = np.array(s.place_point)
high = g[2] + 3.5*u
yaw = s.object_yaw + round((s.tip_euler[2]-s.object_yaw)/math.pi)*math.pi
print('Plan: hover and align, descend, close, lift, carry high and release; budget',s.steps_left)
print('hover',robo.move_to([g[0],g[1],g[2]+2*u],gripper=1,target_yaw=yaw,step_clip=u,max_steps=14))
print('descend',robo.move_to(g.tolist(),gripper=1,target_yaw=yaw,step_clip=0.5*u,max_steps=7))
print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,step_clip=0.4*u,max_steps=11))
print('live',robo.state())