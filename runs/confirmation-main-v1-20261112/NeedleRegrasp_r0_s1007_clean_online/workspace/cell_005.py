dest=robo.state(1).place_point
print('receiver holding; deliver',dest)
print(robo.move_to(dest,-1,arm=1,step_clip=.5*u,max_steps=12))
print(robo.state(1))