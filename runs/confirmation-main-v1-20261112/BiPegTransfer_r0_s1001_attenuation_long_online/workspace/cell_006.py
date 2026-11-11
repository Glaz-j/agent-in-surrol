p1=np.array(robo.state(1).tip_pos);p1[2]=3.725
print('retreat old upward',robo.move_to(p1,1,arm=1,step_clip=.035,max_steps=3))
s=robo.state(0); p=np.array(s.place_point); p[2]=s.tip_pos[2]
print('deliver',robo.move_to(p,-1,arm=0,step_clip=.035,max_steps=6)); print(robo.state(0))