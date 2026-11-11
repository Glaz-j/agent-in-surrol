if active() and (not robo.state(0).holding):
    b = robo.state(1)
    print('Lift source', robo.move_to([b.tip_pos[0], b.tip_pos[1], carry_z], -1, arm=1, step_clip=0.8 * u, max_steps=min(5, b.steps_left)))