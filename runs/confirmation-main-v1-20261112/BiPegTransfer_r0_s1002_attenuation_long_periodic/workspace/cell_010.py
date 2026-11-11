if active() and ready:
    s1 = robo.state(1)
    print('carry', robo.move_to([s1.tip_pos[0], -0.5 * u, carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=budget(8)))
    ready = robo.state(1).holding