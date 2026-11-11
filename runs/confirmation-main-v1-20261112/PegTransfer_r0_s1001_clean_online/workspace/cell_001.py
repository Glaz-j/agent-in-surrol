s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
# Plan ~12 travel +9 descent +4 close +9 lift +9 carry +6 release <=50.
yaw=s.object_yaw
if abs(math.atan2(math.sin(yaw+math.pi-s.tip_euler[2]), math.cos(yaw+math.pi-s.tip_euler[2]))) < abs(math.atan2(math.sin(yaw-s.tip_euler[2]), math.cos(yaw-s.tip_euler[2]))): yaw+=math.pi
print('hover',robo.move_to([g[0],g[1],g[2]+2.5*u],1,target_yaw=yaw,step_clip=u,max_steps=15))