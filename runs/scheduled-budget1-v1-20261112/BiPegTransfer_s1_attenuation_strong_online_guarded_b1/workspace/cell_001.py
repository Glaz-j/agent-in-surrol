s0=robo.state(0); s1=robo.state(1)
print(s0); print(s1)
u=.01*s0.world_scale
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
# Midline handover keeps both grasp sites in their workspaces.
carry1=g1.copy(); carry1[1]=-0.025; carry1[2]=high
hover0=g0+(carry1-g1); hover0[2]=min(3.72, high+.043*s0.world_scale)
hover1=g1.copy(); hover1[2]+=1.5*u
print('planned',hover0,hover1,carry1)
print(robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=10))