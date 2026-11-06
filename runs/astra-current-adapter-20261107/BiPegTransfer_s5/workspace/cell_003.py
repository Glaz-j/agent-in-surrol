s1=robo.state(1); g1=np.array(s1.grasp_point)
print('retry approach',robo.move_to([g1[0],g1[1],g1[2]+.06],1,arm=1,target_yaw=s1.object_yaw,step_clip=.05,max_steps=4))
print('retry descend',robo.move_to(g1.tolist(),1,arm=1,target_yaw=s1.object_yaw,step_clip=.02,max_steps=5))
print(robo.state(1))