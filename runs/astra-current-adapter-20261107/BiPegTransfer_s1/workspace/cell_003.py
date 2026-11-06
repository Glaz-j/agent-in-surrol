print('lift',robo.move_to([g1[0],g1[1],high],-1,arm=1,step_clip=.025,max_steps=7)); print(robo.state(1))
if robo.state(1).holding: print('carry',robo.move_to(hand.tolist(),-1,arm=1,step_clip=.035,max_steps=4))
print('receive state',robo.state(0))