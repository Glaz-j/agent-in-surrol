if not (s_now.terminated or s_now.truncated):
    print('Lift:', robo.move_to([g_now[0], g_now[1], carry_z], gripper=-1, step_clip=0.4 * u_now, max_steps=min(10, s_now.steps_left)))