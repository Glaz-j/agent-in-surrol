if not s.terminated and (not s.truncated) and s.holding:
    place = list(s.place_point)
    print('Transport:', robo.move_to([place[0], place[1], high], gripper=-1, step_clip=0.8 * u, max_steps=min(8, s.steps_left)))
else:
    print('Transport skipped: episode ended or pickup not confirmed.')