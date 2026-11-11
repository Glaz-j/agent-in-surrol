if not s.terminated and (not s.truncated) and s.holding:
    p = np.array(s.place_point, dtype=float)
    horizontal_error = np.linalg.norm(np.array(s.tip_pos[:2]) - p[:2])
    if horizontal_error < 0.015:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))