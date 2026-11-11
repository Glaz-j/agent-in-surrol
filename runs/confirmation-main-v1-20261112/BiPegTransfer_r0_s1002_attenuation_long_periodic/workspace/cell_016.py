if active() and ready:
    s0 = robo.state(0)
    dest = s0.place_point
    available = max(1, s0.steps_left - 5)
    print('deliver', robo.move_to([dest[0], dest[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.7 * u, max_steps=min(6, available)))