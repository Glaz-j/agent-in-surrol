print('Descend', robo.move_to(g, gripper=1, step_clip=0.3*u, max_steps=11))
print('Close', robo.set_gripper(True, steps=4))
print('Lift', robo.move_to(g+[0,0,3.5*u], gripper=-1, max_steps=11))
print(robo.state())