s=robo.state(); print(s)
u=.01*s.world_scale; g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
print('Plan: hover/turn ~11 steps, descend ~9, close 4, lift ~9, transport ~8, release 6; total ~47.')
yaw=s.object_yaw+math.pi
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=.8*u,max_steps=15))