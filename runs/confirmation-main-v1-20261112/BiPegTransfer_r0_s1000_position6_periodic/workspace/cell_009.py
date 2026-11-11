if s1.holding and (not s1.terminated) and (not s1.truncated):
    print(robo.move_to([s1.tip_pos[0], -0.5 * u, carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=6))