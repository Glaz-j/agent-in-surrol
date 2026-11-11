if not s.terminated and (not s.truncated):
    print('Lift:', robo.move_to([pickup[0], pickup[1], carry_z], gripper=-1, step_clip=0.5 * u, max_steps=min(9, s.steps_left)))