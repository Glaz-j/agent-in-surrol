s0,s1=robo.state(0),robo.state(1)
u=0.01*s0.world_scale
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
handoff_y=-abs(g0[1]-g1[1])/2
pred0=g0+np.array([0,handoff_y-g1[1],3*u])
hover0=pred0.copy(); hover0[2]=min(3.72,pred0[2]+0.06)
hover1=g1+np.array([0,0,0.10])
print('approach',robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=10))
print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=0.5*u,max_steps=6))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=0.7*u,max_steps=6))
print('state0',robo.state(0)); print('state1',robo.state(1))