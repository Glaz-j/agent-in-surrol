if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    span_y = a.grasp_point[1] - b.grasp_point[1]
    recipient_y = 0.5 * abs(span_y)
    donor_y = b.tip_pos[1] + recipient_y - a.grasp_point[1]
    donor_y = min(0.0, donor_y)
    print('Midline carry', robo.move_to([b.tip_pos[0], donor_y, carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=min(8, b.steps_left)))