p=g1.copy(); p[1]=-.245
print(robo.move_to(p,1,arm=1,step_clip=.025,max_steps=4))
print(robo.state(1))