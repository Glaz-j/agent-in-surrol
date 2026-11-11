a=robo.state(0); b=robo.state(1)
t=np.array(b.tip_pos); t[1]=0.012
h=np.array(a.grasp_point)+t-np.array(b.tip_pos); h[2]=3.72
print(robo.move_to_both(h,1,t,-1,target_angle0=a.object_yaw,step_clip=.05,max_steps=5))
print(robo.state(0));print(robo.state(1))