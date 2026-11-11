if not s.terminated and (not s.truncated):
    print(robo.move_to([g[0], g[1], carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=min(6, s.steps_left)))