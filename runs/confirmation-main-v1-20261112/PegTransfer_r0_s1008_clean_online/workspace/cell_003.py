place = robo.state().place_point
print('Carry', robo.move_to([place[0],place[1],high], gripper=-1, step_clip=0.8*u, max_steps=11))
print('Release', robo.set_gripper(False, steps=6))
print(robo.state())