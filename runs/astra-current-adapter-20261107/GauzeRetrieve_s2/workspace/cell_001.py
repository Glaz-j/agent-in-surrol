s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); goal=np.array(s.place_point); high=g[2]+3.5*u
print('Plan: hover ~10 steps, descend 9, close 4, lift 9, transport 8, final ascent ~3; under 50.')
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,step_clip=0.8*u,max_steps=13); print('hover',r)