if active() and robo.state(0).holding:
    s0 = robo.state(0)
    dest = s0.place_point
    allowance = max(1, s0.steps_left - 5)
    m = robo.move_to([dest[0], dest[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.8 * u, max_steps=min(9, allowance))
    print(m)
    delivery_ready = m.reached or m.final_dist < 0.1 * u