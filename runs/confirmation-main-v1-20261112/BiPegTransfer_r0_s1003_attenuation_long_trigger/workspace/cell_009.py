if active() and robo.state(1).holding:
    print(robo.move_to([source_grasp[0], handoff_y, carry_z], -1, arm=1, step_clip=0.8 * u, max_steps=min(8, robo.state().steps_left)))