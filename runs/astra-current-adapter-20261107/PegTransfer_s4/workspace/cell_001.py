s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); place=np.array(s.place_point); high=g[2]+3.5*u
# Equivalent yaw nearest current orientation avoids an unnecessary half turn.
yaw=s.object_yaw+round((s.tip_euler[2]-s.object_yaw)/math.pi)*math.pi
print('plan',g,high,place,yaw)
r=robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=0.8*u,max_steps=15); print(r)