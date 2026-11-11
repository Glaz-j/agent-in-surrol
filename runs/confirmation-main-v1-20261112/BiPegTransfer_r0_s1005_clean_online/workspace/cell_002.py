u=.05; g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point); high=g1[2]+3*u
handoff_shift=np.array([0.,-.02-g1[1],0.])
hov0=g0+handoff_shift; hov0[2]=min(high+.043*5,3.724)
hov1=g1+np.array([0,0,1.5*u])
print('parallel approach',robo.move_to_both(hov0.tolist(),1,hov1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=10))
print(robo.state(1))