s=robo.state(); print(s)
u=.01*s.world_scale; g=np.array(s.grasp_point); goal=np.array(s.place_point)
# Budget: hover ~9, descend ~9, close 4, lift ~9, carry ~6, final ~3 =40.
r=robo.move_to((g+[0,0,2.5*u]).tolist(),gripper=1,step_clip=.8*u,max_steps=12); print('hover',r)
if r.reached and not robo.done:
 print('descend',robo.move_to(g.tolist(),gripper=1,step_clip=.3*u,max_steps=11))