if not (s.terminated or s.truncated) and s.holding:
    p = s.place_point or s.desired_goal
    horizontal_error = ((s.tip_pos[0] - p[0]) ** 2 + (s.tip_pos[1] - p[1]) ** 2) ** 0.5
    if horizontal_error < 0.008:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Release withheld: horizontal error', horizontal_error)