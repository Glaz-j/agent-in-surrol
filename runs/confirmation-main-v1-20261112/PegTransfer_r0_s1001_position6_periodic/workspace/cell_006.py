if not s.terminated and (not s.truncated):
    print('Lift:', robo.move_to([grasp[0], grasp[1], transport_z], gripper=-1, step_clip=0.4 * u, max_steps=min(10, s.steps_left)))