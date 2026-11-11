if active():
    print(robo.move_to([source_grasp[0], source_grasp[1], carry_z], -1, arm=1, step_clip=0.8 * u, max_steps=min(6, robo.state().steps_left)))