u=.05; g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point); high=g1[2]+3*u; carry=g1.copy(); carry[1]=-.02; carry[2]=high; hover0=g0+(carry-g1); hover0[2]=3.725; hover1=g1+np.array([0,0,2*u]); yaw0=s0.object_yaw+math.pi; yaw1=s1.object_yaw
print('approach',robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=yaw0,target_angle1=yaw1,step_clip=u,max_steps=9))
print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.5*u,max_steps=6))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.7*u,max_steps=6))
print(robo.state(1))