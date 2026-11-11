p=np.array(robo.state().place_point)
print(robo.move_to([p[0],p[1],high],gripper=-1,step_clip=0.05,max_steps=12))
print(robo.state())