s0=robo.state(0); s1=robo.state(1)
u=.01*s0.world_scale
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
handoff1=np.array([g1[0],-.025,high])
hover0=np.array([g0[0],-.025+(g0[1]-g1[1]),3.723])
def report(label, result):
 print(label,result)
 print('states',robo.state(0),robo.state(1))
def active():
 s=robo.state(); return not(s.terminated or s.truncated)
report('simultaneous hover',robo.move_to_both(hover0.tolist(),1,[g1[0],g1[1],g1[2]+.07],1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,tol=.002,max_steps=9))
if active(): report('source descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.5*u,max_steps=5))
if active(): report('source close',robo.set_gripper(True,arm=1,steps=3))
if active(): report('source lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.7*u,tol=.002,max_steps=6))
if active() and robo.state(1).holding:
 report('carry to handoff',robo.move_to(handoff1.tolist(),-1,arm=1,step_clip=.7*u,tol=.002,max_steps=8))