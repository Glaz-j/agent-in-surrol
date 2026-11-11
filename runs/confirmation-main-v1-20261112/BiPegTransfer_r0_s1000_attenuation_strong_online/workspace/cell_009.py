p=robo.state(0).place_point
print(robo.move_to([p[0],p[1],3.6819],-1,arm=0,step_clip=.05,max_steps=5)); print(robo.state(0))