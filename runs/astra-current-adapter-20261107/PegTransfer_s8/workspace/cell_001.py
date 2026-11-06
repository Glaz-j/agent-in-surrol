s=robo.state(); print(s)
u=.01*s.world_scale; g=np.array(s.grasp_point); high=g[2]+3.5*u; place=np.array(s.place_point)
yaw=s.object_yaw+math.pi
print('hover',robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=.8*u,max_steps=13))