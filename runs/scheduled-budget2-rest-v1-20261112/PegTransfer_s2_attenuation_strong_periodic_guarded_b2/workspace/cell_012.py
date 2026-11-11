if not (s.terminated or s.truncated) and s.holding:
    p = s.place_point
    xy_error = math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1])
    if xy_error <= 0.01:
        print('Release above peg:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Not releasing away from target; lateral residual:', xy_error)