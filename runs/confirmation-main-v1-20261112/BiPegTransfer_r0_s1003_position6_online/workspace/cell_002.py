u=.05; g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point); high=g1[2]+3*u
handoff_y=-.035
hover0=[g0[0],g0[1]+handoff_y-g1[1],3.725]
hover1=g1+np.array([0,0,.075])
print(robo.move_to_both(hover0,1,hover1,1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=8))
print(robo.state(1))