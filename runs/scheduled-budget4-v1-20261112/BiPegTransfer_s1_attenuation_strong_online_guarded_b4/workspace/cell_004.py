s=robo.state(0)
p=s.place_point
print('transport',robo.move_to([p[0],p[1],s.tip_pos[2]],-1,arm=0,step_clip=.04,max_steps=9))
print(robo.state(0))