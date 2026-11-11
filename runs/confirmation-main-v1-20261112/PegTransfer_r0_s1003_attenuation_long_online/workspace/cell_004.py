p=robo.state().place_point
print(robo.move_to([p[0],p[1],high],gripper=-1,step_clip=u,tol=0.002,max_steps=9))
print(robo.state())