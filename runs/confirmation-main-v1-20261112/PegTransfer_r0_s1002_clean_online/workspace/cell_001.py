s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); place=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw
# Equivalent grasp orientation nearest initial tool yaw.
yaw=min([yaw+k*math.pi for k in range(-2,3)], key=lambda a: abs(math.atan2(math.sin(a-s.tip_euler[2]),math.cos(a-s.tip_euler[2]))))
print('Plan: hover/turn ~8, descend ~9, close 4, lift ~9, carry ~5, release 6; high',high,'yaw',yaw)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],1,target_yaw=yaw,step_clip=0.8*u,max_steps=12))