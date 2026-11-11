print(robo.move_to(g1, 1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.025 * 1.3), max_steps=6))
print(robo.set_gripper(True, arm=1, steps=3))