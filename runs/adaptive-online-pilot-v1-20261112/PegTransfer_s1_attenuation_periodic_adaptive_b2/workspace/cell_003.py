s = robo.state()
print('Lift', robo.move_to([s.tip_pos[0], s.tip_pos[1], 3.713], gripper=-1, step_clip=0.02, max_steps=10))
print(robo.state())