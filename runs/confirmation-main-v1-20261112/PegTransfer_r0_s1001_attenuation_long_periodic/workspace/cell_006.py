if not s.terminated and (not s.truncated):
    print(robo.move_to([grasp[0], grasp[1], transport_z], gripper=-1, step_clip=0.52 * u, max_steps=min(9, s.steps_left)))