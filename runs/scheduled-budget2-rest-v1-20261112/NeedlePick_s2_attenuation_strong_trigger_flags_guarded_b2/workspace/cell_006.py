if not live.terminated and (not live.truncated):
    print('Lift:', robo.move_to([float(pickup[0]), float(pickup[1]), carry_z], gripper=-1, step_clip=0.4 * unit, max_steps=min(12, live.steps_left)))