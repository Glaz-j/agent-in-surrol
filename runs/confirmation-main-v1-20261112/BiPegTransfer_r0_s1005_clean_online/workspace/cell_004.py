print('carry to handoff',robo.move_to([g1[0],-.02,high],-1,arm=1,step_clip=.035,max_steps=3))
print(robo.state(0));print(robo.state(1))