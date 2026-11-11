if s.holding and (not s.terminated) and (not s.truncated):
    print(robo.move_to([s.tip_pos[0], -0.5 * u, carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=min(8, s.steps_left)))