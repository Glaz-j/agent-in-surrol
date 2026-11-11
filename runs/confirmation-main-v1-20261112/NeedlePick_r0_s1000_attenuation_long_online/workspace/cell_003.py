g2=np.array(robo.state().grasp_point)
print('Retry approach',robo.move_to(g2.tolist(),gripper=1,target_yaw=robo.state().object_yaw,step_clip=u,max_steps=5))
print(robo.state())