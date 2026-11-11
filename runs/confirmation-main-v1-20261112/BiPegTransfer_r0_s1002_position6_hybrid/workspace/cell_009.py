if active():
    lift = [g_source[0], g_source[1], transport_z]
    print('Lift', robo.move_to(lift, -1, arm=1, step_clip=0.9 * u, max_steps=min(5, robo.state().steps_left)))