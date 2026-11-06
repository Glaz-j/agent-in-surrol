print('deliver needle',robo.move_to(robo.state(1).place_point,-1,arm=1,step_clip=0.5*u,max_steps=12))
print(robo.state(1))