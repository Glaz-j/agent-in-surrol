p=np.array(robo.state().place_point)
print('Carry',robo.move_to([p[0],p[1],high], gripper=-1,step_clip=0.8*u,max_steps=14))
print(robo.state())