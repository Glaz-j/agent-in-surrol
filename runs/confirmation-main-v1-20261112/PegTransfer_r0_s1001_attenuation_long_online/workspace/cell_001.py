s=robo.state(); print(s)
u=0.01*s.world_scale; g=np.array(s.grasp_point); high=g[2]+3.5*u; place=np.array(s.place_point)
yaw=s.object_yaw
# Equivalent grasp yaw nearest initial orientation.
yaw += round((s.tip_euler[2]-yaw)/math.pi)*math.pi
print('Plan: hover/turn, descend, close, lift, translate, release. High:',high,'yaw:',yaw)
print(robo.move_to([g[0],g[1],g[2]+2.5*u],1,target_yaw=yaw,step_clip=0.8*u,max_steps=17))