if active():
    s = robo.state(1)
    lift = [s.tip_pos[0], s.tip_pos[1], carry_z]
    print(robo.move_to(lift, -1, arm=1, step_clip=0.7 * u, max_steps=7))