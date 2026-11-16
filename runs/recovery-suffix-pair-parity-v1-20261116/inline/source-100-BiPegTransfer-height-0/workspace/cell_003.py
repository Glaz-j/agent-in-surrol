print(robo.move_to(g1.tolist(), 1, arm=1, step_clip=0.025, max_steps=6))
print(robo.set_gripper(True, arm=1, steps=3))
print(robo.move_to([g1[0], g1[1], g1[2] + 3 * u], -1, arm=1, step_clip=0.035, max_steps=6))
print(robo.state(1))