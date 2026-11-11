s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); place=np.array(s.place_point); high=g[2]+3.5*u
print('plan hover/descend/close/lift/translate/release',high)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=u,max_steps=15))