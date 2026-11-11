if not (s.terminated or s.truncated) and s.holding:
    p = s.place_point
    travel_budget = s.steps_left - 6
    if travel_budget > 0:
        print('Transport:', robo.move_to([p[0], p[1], transport_z], gripper=-1, step_clip=0.8 * u, max_steps=travel_budget))
else:
    print('Transport skipped: episode ended or lift did not establish attachment.')