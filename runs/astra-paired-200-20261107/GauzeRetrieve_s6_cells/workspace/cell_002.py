print(robo.move_to(g.tolist(), gripper=1, step_clip=0.3*u, max_steps=12))
print(robo.set_gripper(True, steps=4))
print(robo.move_to((g + [0,0,3.5*u]).tolist(), gripper=-1, max_steps=12))
print(robo.state())