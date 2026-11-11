s0=robo.state(0); s1=robo.state(1)
u=.01*s0.world_scale
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
handoff1=np.array([g1[0],-0.022,high])
hov0=g0+(handoff1-g1); hov0[2]=3.72
hov1=g1+np.array([0,0,2*u])
print('travel',robo.move_to_both(hov0,1,hov1,1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=9))
print('descend',robo.move_to(g1,1,arm=1,step_clip=.5*u,max_steps=6))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.7*u,max_steps=6))
print('after lift',robo.state(1))
if robo.state(1).holding and not robo.done:
 print('carry',robo.move_to(handoff1,-1,arm=1,step_clip=.7*u,max_steps=8))
print('current0',robo.state(0)); print('current1',robo.state(1))