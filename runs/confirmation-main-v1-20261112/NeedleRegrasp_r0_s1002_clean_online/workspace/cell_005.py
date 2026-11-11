target=robo.state(1).place_point
print('deliver with receiving arm',robo.move_to(target,-1,arm=1,step_clip=.5*u,max_steps=12))
print(robo.state(1))