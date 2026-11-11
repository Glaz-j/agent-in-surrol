s1=robo.state(1); g1=np.array(s1.grasp_point); high=g1[2]+.15
print('descend',robo.move_to(g1.tolist(),1,arm=1,target_yaw=s1.object_yaw,step_clip=.025,max_steps=5))
print('close',robo.set_gripper(True,arm=1,steps=3))
print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.035,max_steps=6))
print(robo.state(1))