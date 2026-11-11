print(robo.move_to([g1[0], -0.025, high], -1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.035 * 1.15), max_steps=8))
print(robo.state(0))
print(robo.state(1))