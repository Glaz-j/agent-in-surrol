if not s.terminated and (not s.truncated):
    p = s.place_point
    error = math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1])
    if s.holding and error < 0.01:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Release withheld:', 'holding=', s.holding, 'target XY error=', error)