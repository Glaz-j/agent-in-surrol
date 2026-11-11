s0,s1=robo.state(0),robo.state(1)
u=.01*s0.world_scale
g0,g1=np.array(s0.grasp_point),np.array(s1.grasp_point)
def aligned(s):
    return s.tip_euler[2]+((s.object_yaw-s.tip_euler[2]+math.pi/2)%math.pi-math.pi/2)
y0,y1=aligned(s0),aligned(s1)
high=g1[2]+3*u
carry=np.array([g1[0],-.022,high])
hov0=g0+(carry-g1); hov0[2]=3.72
hov1=g1.copy(); hov1[2]+=.075
print('approach',robo.move_to_both(hov0.tolist(),1,hov1.tolist(),1,target_angle0=y0,target_angle1=y1,step_clip=u,max_steps=9))
print('descend',robo.move_to(g1.tolist(),1,arm=1,target_yaw=y1,step_clip=.5*u,max_steps=5))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.5*u,max_steps=8))
print('after lift',robo.state(1))
if robo.state(1).holding and not robo.done:
    print('carry',robo.move_to(carry.tolist(),-1,arm=1,step_clip=.7*u,max_steps=4))
print('state0',robo.state(0));print('state1',robo.state(1))