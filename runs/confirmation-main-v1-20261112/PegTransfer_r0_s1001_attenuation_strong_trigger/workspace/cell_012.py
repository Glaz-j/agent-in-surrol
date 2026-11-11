if s.holding and (not s.terminated) and (not s.truncated):
    p = s.place_point
    horizontal_error = float(np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(p[:2])))
    if horizontal_error < 0.2 * u:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))