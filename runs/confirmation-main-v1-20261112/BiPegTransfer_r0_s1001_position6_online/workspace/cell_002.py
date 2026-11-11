u=.05; g1=np.array(s1.grasp_point); high=g1[2]+3*u
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
hover0=[s0.grasp_point[0],.018,3.72]; hover1=g1+np.array([0,0,.10])
print(robo.move_to_both(hover0,1,hover1,1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=10))