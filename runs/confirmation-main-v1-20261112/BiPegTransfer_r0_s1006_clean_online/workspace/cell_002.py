g1=np.array(s1.grasp_point); carry_z=g1[2]+3*u
handoff_y=-0.025
h0=np.array(s0.grasp_point)+np.array([0,handoff_y-g1[1],0]);h0[2]=3.725
h1=g1+np.array([0,0,.10])
print(robo.move_to_both(h0,1,h1,1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=u,max_steps=8))
print(robo.state(0));print(robo.state(1))