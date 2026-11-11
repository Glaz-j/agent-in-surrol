if not current.terminated and (not current.truncated):
    print('Close:', robo.set_gripper(True, steps=min(4, current.steps_left)))
    current = robo.state()
    if not current.terminated and (not current.truncated):
        print('Lift:', robo.move_to([float(pickup[0]), float(pickup[1]), transport_z], gripper=-1, step_clip=0.4 * unit, max_steps=min(12, current.steps_left)))