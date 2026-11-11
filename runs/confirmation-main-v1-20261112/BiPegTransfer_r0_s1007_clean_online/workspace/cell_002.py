u=.05
g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point)
high=g1[2]+3*u
carry1=np.array([g1[0],-.025,high])
hov0=g0+(carry1-g1); hov0[2]=3.72
hov1=g1+np.array([0,0,.1])
print(robo.move_to_both(hov0.tolist(),1,hov1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=10))