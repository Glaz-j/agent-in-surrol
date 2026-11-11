print(robo.move_to(g.tolist(), gripper=1, step_clip=0.025, max_steps=7))
print(robo.set_gripper(True, steps=4))