s=robo.state(1)
print(robo.move_to(s.place_point,-1,arm=1,step_clip=.5*u,max_steps=10))
print(robo.state(1))