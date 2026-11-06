u=.05; g1=np.array(s1.grasp_point); delta=np.array(s0.grasp_point)-g1; high=g1[2]+3*u; hand1=np.array([g1[0],-delta[1]/2,high]); hover0=hand1+delta; hover0[2]=3.72; hover1=g1+np.array([0,0,.10]); a0=s0.object_yaw+math.pi; a1=s1.object_yaw
print('approach',robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=a0,target_angle1=a1,step_clip=.05,max_steps=8))
print('descend',robo.move_to(g1.tolist(),1,arm=1,step_clip=.025,max_steps=6))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.035,max_steps=6))
print(robo.state(1))