u=.05
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
handoff_y=-.02
shift=handoff_y-g1[1]
hov0=g0+np.array([0,shift,0]); hov0[2]=3.72
hov1=g1+np.array([0,0,.075])
yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('plan: parallel approach ~8, descent 4, close 3, lift 8, handoff 9, delivery/release 12')
print(robo.move_to_both(hov0.tolist(),1,hov1.tolist(),1,target_angle0=yaw0,target_angle1=yaw1,step_clip=.05,max_steps=12))