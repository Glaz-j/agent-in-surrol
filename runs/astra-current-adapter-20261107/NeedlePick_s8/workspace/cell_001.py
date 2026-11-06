s=robo.state(); g=np.array(s.grasp_point); u=.01*s.world_scale; goal=np.array(s.place_point); high=g[2]+3.5*u
print(s)
print('Plan: hover/align ~11, descend ~9, close 4, lift ~9, transfer ~5; total ~38 steps')
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=.8*u,max_steps=14)
print('hover',r)