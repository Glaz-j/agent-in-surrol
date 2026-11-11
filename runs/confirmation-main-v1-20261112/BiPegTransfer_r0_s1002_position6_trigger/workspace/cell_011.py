if active and (not robo.done):
    s1 = robo.state(1)
    print(robo.move_to([s1.tip_pos[0], s1.tip_pos[1], hover_z], 1, arm=1, step_clip=u, max_steps=2))
    s0 = robo.state(0)
    print(s0)
    active = s0.holding and (not s0.truncated)
    if active and (not robo.done):
        destination = s0.place_point
        print(robo.move_to([destination[0], destination[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.91 * u, max_steps=min(7, s0.steps_left)))