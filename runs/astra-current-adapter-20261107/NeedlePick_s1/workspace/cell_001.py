s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); goal=np.array(s.place_point); high=g[2]+3.5*u
print('Plan: hover/turn ~9 steps, descend ~9, close 4, lift ~9, transport ~2; budget 50')
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=0.8*u,max_steps=14); print('hover',r)