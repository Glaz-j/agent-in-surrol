u=.05
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
handoff_y=-.025
h0=g0+np.array([0,handoff_y-g1[1],0]); h0[2]=3.725
hover1=g1+np.array([0,0,.1])
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('approach',robo.move_to_both(h0.tolist(),1,hover1.tolist(),1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=9))
print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.025,max_steps=6))