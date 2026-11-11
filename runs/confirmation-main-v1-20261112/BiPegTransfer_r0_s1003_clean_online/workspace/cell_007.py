a=robo.state(0); p=a.place_point
print(robo.move_to([p[0],p[1],a.tip_pos[2]],-1,arm=0,step_clip=.7*u,max_steps=8))
print(robo.state(0))