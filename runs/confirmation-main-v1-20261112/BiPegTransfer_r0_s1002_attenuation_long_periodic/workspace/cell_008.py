if active():
    print('lift donor', robo.move_to([s1.tip_pos[0], s1.tip_pos[1], carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=budget(6)))
    ready = robo.state(1).holding