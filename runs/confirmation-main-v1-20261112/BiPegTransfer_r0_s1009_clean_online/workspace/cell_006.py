r1=robo.state(1)
print(robo.move_to([r1.tip_pos[0],r1.tip_pos[1],3.724],1,arm=1,step_clip=.035,max_steps=3))
p=robo.state(0).place_point
print(robo.move_to([p[0],p[1],high],-1,arm=0,step_clip=.035,max_steps=7))
print(robo.state(0))