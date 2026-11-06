s=robo.state(); print(robo.task, s)
g=np.array(s.desired_goal); u=0.01*s.world_scale
r=robo.move_to([g[0],g[1],g[2]+1.0*u],gripper=1.0,step_clip=u,max_steps=15)
print(r)
if not robo.done:
    print(robo.move_to(g.tolist(),gripper=1.0,step_clip=0.4*u,max_steps=10))
print(robo.state())