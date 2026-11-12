g1 = np.array(robo.state(1).grasp_point)
print(robo.move_to((g1 + [0, 0, 0.008]).tolist(), 1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.025 * 1.3), max_steps=3))
print(robo.move_to(g1.tolist(), 1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.015 * 1.3), max_steps=3))