retreat=np.array(robo.state(0).tip_pos); retreat[0]-=.12
print('retreat',robo.move_to(retreat.tolist(),1,arm=0,step_clip=.5*u,max_steps=8))
s=robo.state(1); print(s)
if s.holding and not robo.done:
 print('deliver',robo.move_to(s.place_point,-1,arm=1,step_clip=.5*u,max_steps=14))
 print(robo.state(1))