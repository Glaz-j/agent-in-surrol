if s0.holding and (not s0.terminated) and (not s0.truncated) and (s0.steps_left > 5):
    dest = s0.place_point
    print(robo.move_to([dest[0], dest[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.7 * u, tol=0.05 * u, max_steps=min(10, s0.steps_left - 5)))