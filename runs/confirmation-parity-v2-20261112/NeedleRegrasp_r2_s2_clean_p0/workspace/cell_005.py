place=robo.state(1).place_point
print(robo.move_to(list(place),-1,arm=1,step_clip=.5*u,max_steps=12))
print(robo.state(1))