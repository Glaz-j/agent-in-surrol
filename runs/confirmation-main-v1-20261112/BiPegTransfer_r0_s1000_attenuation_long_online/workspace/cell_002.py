high=g1[2]+3*u
handoff1=np.array([g1[0],-.02,high])
hover0=handoff1+(g0-g1); hover0[2]=3.725
hover1=g1+np.array([0,0,.10])
print(robo.move_to_both(hover0,1,hover1,1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=8))
print(robo.state(0)); print(robo.state(1))