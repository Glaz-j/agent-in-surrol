s0=robo.state(0); s1=robo.state(1)
u=0.01*s0.world_scale
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
print(robo.move_to_both([g0[0],0.025,3.725],1,[g1[0],g1[1],g1[2]+2*u],1,target_angle0=s0.object_yaw+math.pi,target_angle1=s1.object_yaw,step_clip=u,max_steps=9))
print(robo.state(0)); print(robo.state(1))