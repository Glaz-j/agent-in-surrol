s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw+math.pi
print('Plan: hover/turn ~10, descend ~9, grip 4, lift ~9, carry ~8, release 6 = 46 steps')
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=0.8*u,max_steps=13); print(r)