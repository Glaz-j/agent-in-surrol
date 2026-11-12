print(robo.move_to(g1.tolist(), 1, arm=1, target_yaw=yaw1, step_clip=min(0.01 * robo.world_scale, 0.025 * 1.3), max_steps=5))
print(robo.set_gripper(True, arm=1, steps=3))
print(robo.move_to([g1[0], g1[1], high], -1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.025 * 1.3), max_steps=7))
print(robo.state(1))