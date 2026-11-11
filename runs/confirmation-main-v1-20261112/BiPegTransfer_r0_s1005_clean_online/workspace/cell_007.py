p=robo.state(0).place_point
print('deliver',robo.move_to([p[0],p[1],gh[2]],-1,arm=0,step_clip=.035,max_steps=10))
print(robo.state(0))