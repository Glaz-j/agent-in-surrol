if not (s.terminated or s.truncated):
    print('Lift:', robo.move_to([g[0], g[1], transport_z], gripper=-1, step_clip=0.4 * u, max_steps=min(10, s.steps_left)))