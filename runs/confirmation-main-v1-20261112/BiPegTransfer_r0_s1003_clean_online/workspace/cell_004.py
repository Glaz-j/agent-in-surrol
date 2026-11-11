print(robo.move_to(handoff1.tolist(),-1,arm=1,step_clip=.7*u,max_steps=8))
print(robo.state(0)); print(robo.state(1))