s0=robo.state(0); s1=robo.state(1)
print(s0); print(s1)
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point); u=.01*s0.world_scale
high=g1[2]+3*u
handoff1=np.array([g1[0],-.025,high]); predicted0=handoff1+(g0-g1)
hover0=predicted0.copy(); hover0[2]=min(3.72,high+.07)
hover1=g1+np.array([0,0,.075])
print('plan',high,handoff1,hover0,hover1)
print(robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw+math.pi,target_angle1=s1.object_yaw,step_clip=u,max_steps=9))