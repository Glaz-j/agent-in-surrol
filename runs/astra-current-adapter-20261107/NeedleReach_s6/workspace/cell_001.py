s=robo.state(); print(robo.task,s)
u=0.01*s.world_scale
g=list(s.desired_goal)
hover=[g[0],g[1],g[2]+1.5*u]
r=robo.move_to(hover,gripper=1,step_clip=u,max_steps=15)
print(r)
if not robo.done and r.reached:
    print(robo.move_to(g,gripper=1,step_clip=0.4*u,max_steps=12))
print(robo.state())