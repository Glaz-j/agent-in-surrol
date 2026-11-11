if not s.terminated and (not s.truncated) and s.holding:
    p = s.place_point
    error = ((s.tip_pos[0] - p[0]) ** 2 + (s.tip_pos[1] - p[1]) ** 2) ** 0.5
    if error <= 0.001 * s.world_scale:
        print('Release and settle', robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Release withheld: lateral alignment error', error)