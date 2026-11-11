print('Retry with equivalent jaw alignment, rotated by pi.')
print(robo.move_to(g.tolist(),gripper=1,target_yaw=s.object_yaw+math.pi,step_clip=u,max_steps=7))
print(robo.state())