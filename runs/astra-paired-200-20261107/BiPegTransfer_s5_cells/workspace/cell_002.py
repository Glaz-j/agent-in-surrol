u=.05
g1=np.array(s1.grasp_point); high=g1[2]+3*u
handoff1=np.array([g1[0],-.025,high]); h0=np.array(s0.grasp_point)+(handoff1-g1); h0[2]=3.725
hover1=g1+np.array([0,0,.10])
print('Plan: parallel approach 6, descend 4, close 3, lift 8, carry 7, handoff 7, deliver/release 10 steps')
print(robo.move_to_both(h0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw+math.pi,target_angle1=s1.object_yaw,step_clip=.05,max_steps=8))