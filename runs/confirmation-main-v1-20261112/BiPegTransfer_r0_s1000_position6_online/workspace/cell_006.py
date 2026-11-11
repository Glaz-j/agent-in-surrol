p1=np.array(robo.state(1).tip_pos);p1[2]=3.724
print(robo.move_to(p1,1,arm=1,step_clip=.035,max_steps=2))
p=np.array(robo.state(0).place_point);p[2]=high
print(robo.move_to(p,-1,arm=0,step_clip=.035,max_steps=10))
print(robo.state(0))