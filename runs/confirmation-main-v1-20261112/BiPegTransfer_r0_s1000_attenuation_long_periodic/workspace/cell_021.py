if s0.holding and (not s0.terminated) and (not s0.truncated):
    dest = s0.place_point
    error_xy = np.linalg.norm(np.array(s0.tip_pos[:2]) - np.array(dest[:2]))
    if error_xy < 0.2 * u:
        print(robo.set_gripper(False, arm=0, steps=min(6, s0.steps_left)))