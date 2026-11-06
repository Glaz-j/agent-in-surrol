s=robo.state(); g=np.array(s.grasp_point); u=.01*s.world_scale; goal=np.array(s.place_point); high=g[2]+3.5*u
print(s)
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,step_clip=.8*u,max_steps=12); print('hover',r)
if r.reached and not robo.done:
 print('descend',robo.move_to(g.tolist(),gripper=1,step_clip=.3*u,max_steps=12))