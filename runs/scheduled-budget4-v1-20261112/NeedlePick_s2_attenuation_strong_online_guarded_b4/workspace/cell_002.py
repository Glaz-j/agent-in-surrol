s=robo.state(); g=np.array(s.grasp_point)
print('Retry approach with equivalent reversed jaw alignment',robo.move_to(g,gripper=1,target_yaw=s.object_yaw+math.pi,step_clip=0.05,max_steps=7))
print(robo.state())