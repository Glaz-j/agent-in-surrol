s0,s1=robo.state(0),robo.state(1)
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point); u=.05
high=g1[2]+3*u
handoff_y=-(g0[1]-g1[1])/2
hover0=[g0[0],-handoff_y,3.725]
hover1=g1+np.array([0,0,.10])
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('approach',robo.move_to_both(hover0,1,hover1,1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=9))