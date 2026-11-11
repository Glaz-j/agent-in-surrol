place=np.array(robo.state().place_point)
print('carry',robo.move_to([place[0],place[1],high],gripper=-1,step_clip=.8*u,max_steps=10))
print(robo.state())