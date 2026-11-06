u=.05
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
span=g0-g1
carry1=g1.copy(); carry1[1]=-span[1]/2; carry1[2]=high
hover0=carry1+span; hover0[2]=3.725
hover1=g1+np.array([0,0,.1])
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('plan',high,carry1,hover0)
print(robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=12))