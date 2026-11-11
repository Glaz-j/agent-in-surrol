s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw
# Pick equivalent yaw closest to initial tool yaw.
yaw=min([yaw-math.pi,yaw,yaw+math.pi],key=lambda a: abs((a-s.tip_euler[2]+math.pi)%(2*math.pi)-math.pi))
print('plan hover, descend, close, lift, carry, release; high=',high,'yaw=',yaw)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=yaw,step_clip=0.05,max_steps=14))