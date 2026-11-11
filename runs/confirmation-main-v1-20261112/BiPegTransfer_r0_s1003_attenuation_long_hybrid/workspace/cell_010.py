if not s1.terminated and (not s1.truncated):
    print(robo.move_to([g1[0], g1[1], high], -1, arm=1, step_clip=0.8 * u, max_steps=6))