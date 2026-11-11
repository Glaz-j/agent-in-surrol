place=robo.state(0).place_point
print(robo.move_to([place[0],place[1],high],-1,arm=0,step_clip=u,max_steps=5))
print(robo.state(0))