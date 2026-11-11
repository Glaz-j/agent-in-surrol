u=.01*s0.world_scale
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
carry1=np.array([g1[0],-.025,high])
hover0=np.array([g0[0], g0[1]+(-.025-g1[1]),3.725])
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('hover',robo.move_to_both(hover0,1,g1+[0,0,.10],1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=9))
print('descend',robo.move_to(g1,1,arm=1,target_yaw=yaw1,step_clip=.025,max_steps=6))