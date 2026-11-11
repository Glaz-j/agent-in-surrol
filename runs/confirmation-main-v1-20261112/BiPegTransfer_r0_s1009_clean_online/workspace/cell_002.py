u=.05; g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point); high=g1[2]+3*u
handoff_delta=np.array([0., .04, 0.])
h0=g0+handoff_delta; h0[2]=3.72
h1=g1+np.array([0,0,.10])
print(robo.move_to_both(h0.tolist(),1,h1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=9))