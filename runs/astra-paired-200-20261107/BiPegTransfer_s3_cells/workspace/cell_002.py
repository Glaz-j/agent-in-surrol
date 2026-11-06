u=.05
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
handoff1=np.array([g1[0],-.025,high])
hover0=np.array([g0[0],-.025+(g0[1]-g1[1]),3.725])
print('initial simultaneous travel',robo.move_to_both(hover0,1,[g1[0],g1[1],g1[2]+.1],1,target_angle0=s0.object_yaw+math.pi,target_angle1=s1.object_yaw,step_clip=.05,max_steps=9))