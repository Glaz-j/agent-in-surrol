s=robo.state(1)
print('deliver needle',robo.move_to(s.place_point,-1,arm=1,step_clip=0.025,max_steps=8))
print(robo.state(1))