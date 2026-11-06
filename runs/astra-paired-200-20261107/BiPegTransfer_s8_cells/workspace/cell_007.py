place=robo.state(0).place_point
print(robo.move_to([place[0],place[1],p0[2]],-1,arm=0,step_clip=.035,max_steps=10))
print(robo.state(0))