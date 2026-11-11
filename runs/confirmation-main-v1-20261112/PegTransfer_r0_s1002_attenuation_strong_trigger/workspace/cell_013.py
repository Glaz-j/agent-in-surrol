if not s.terminated and (not s.truncated) and s.holding:
    lateral_error = np.linalg.norm(np.array(s.tip_pos[:2]) - np.array(place[:2]))
    if lateral_error < 0.01 * u and s.steps_left > 6:
        print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    elif lateral_error < 0.2 * u:
        print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Placement not reached; keeping the block grasped.')