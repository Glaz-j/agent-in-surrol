if not s.terminated and (not s.truncated) and (np.linalg.norm(np.array(s.tip_pos) - np.array(s.grasp_point)) < 0.25 * u):
    print(robo.set_gripper(True, arm=0, steps=min(3, s.steps_left)))