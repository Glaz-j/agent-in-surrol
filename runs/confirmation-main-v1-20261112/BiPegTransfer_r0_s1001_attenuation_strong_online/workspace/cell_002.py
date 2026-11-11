s0=robo.state(0); s1=robo.state(1)
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point); u=.05
high=g1[2]+3*u
handoff1=np.array([g1[0],-.025,high])
hover0=g0+(handoff1-g1); hover0[2]=3.72
hover1=g1+np.array([0,0,.10])
print('approach',robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=10))