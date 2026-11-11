u=.05
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
carry1=g1+np.array([0,.22901,.15])
hover0=g0+(carry1-g1); hover0[2]=3.72
hover1=g1+np.array([0,0,.075])
print('approach',robo.move_to_both(hover0,1,hover1,1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=10))