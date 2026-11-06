dest=robo.state(1).place_point
print('handoff verified; arm1 delivers needle')
print(robo.move_to(list(dest),-1,arm=1,step_clip=.025,max_steps=10))
print(robo.state(1))