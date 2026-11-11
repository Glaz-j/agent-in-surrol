p=robo.state(1).place_point
print(robo.move_to(p,-1,arm=1,step_clip=.025,max_steps=10)); print(robo.state(1))