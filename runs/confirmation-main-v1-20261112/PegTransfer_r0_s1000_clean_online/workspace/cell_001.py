s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); place=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw
# Use the equivalent jaw alignment closest to the current yaw.
yaw=min([yaw-math.pi,yaw,yaw+math.pi],key=lambda a:abs(math.atan2(math.sin(a-s.tip_euler[2]),math.cos(a-s.tip_euler[2]))))
print('Plan: hover/align ~12, descend ~9, close 4, lift ~9, carry ~12, release 6; use full-speed empty traverse to save steps.', 'yaw',yaw,'high',high)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=u,max_steps=14))