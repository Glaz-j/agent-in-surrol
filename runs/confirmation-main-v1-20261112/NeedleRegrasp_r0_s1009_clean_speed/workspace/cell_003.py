g1 = np.array(robo.state(1).grasp_point)
hover = g1.copy()
hover[2] += 0.16 * u
print(robo.move_to(hover.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=3))
print(robo.move_to(g1.tolist(), 1, arm=1, target_pitch=-math.pi / 6, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=3))
print(robo.set_gripper(True, arm=1, steps=4))
print(robo.state(1))