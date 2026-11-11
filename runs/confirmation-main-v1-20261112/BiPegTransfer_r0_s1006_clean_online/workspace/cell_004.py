print(robo.move_to([g1[0],handoff_y,carry_z],-1,arm=1,step_clip=.7*u,max_steps=5))
print(robo.state(0));print(robo.state(1))