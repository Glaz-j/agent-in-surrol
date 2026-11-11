s0,s1=robo.state(0),robo.state(1)
u=.01*s0.world_scale
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
handoff_y=-0.025
hover0=[g0[0],g0[1]+handoff_y-g1[1],min(3.725,high+.043*s0.world_scale)]
yaw0=s0.object_yaw+math.pi
yaw1=s1.object_yaw
print('approach',robo.move_to_both(hover0,1,[g1[0],g1[1],g1[2]+.10],1,target_angle0=yaw0,target_angle1=yaw1,step_clip=u,max_steps=10))
print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.5*u,max_steps=7))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.5*u,max_steps=8))
print(robo.state(0)); print(robo.state(1))