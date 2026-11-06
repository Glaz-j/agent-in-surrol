s = robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); place=np.array(s.place_point)
yaw=s.object_yaw
high=g[2]+3.5*u
print('Plan: hover/turn ~12, descend ~9, close 4, lift ~9, carry ~8, release 6; total ~48 steps', 'high', high)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=1.0*u,max_steps=15))