dest=robo.state(1).place_point
print(robo.move_to(dest,-1,arm=1,step_clip=0.5*u,max_steps=10))
print(robo.state(1))