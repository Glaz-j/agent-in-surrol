if active() and robo.state(arm=1).holding:
    a = robo.state(arm=0)
    b = robo.state(arm=1)
    span_y = a.grasp_point[1] - b.grasp_point[1]
    donor_y = -abs(span_y) / 2.0
    carry = [b.tip_pos[0], donor_y, transport_z]
    print('Carry to handoff', robo.move_to(carry, -1, arm=1, step_clip=0.7 * u, max_steps=min(8, robo.state().steps_left)))