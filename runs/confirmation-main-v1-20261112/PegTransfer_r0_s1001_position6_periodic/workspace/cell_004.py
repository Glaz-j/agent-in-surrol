if not s.terminated and (not s.truncated):
    error = np.linalg.norm(np.array(s.tip_pos) - np.array(grasp))
    if error > 0.02 * u:
        print(robo.move_to(grasp, gripper=1, step_clip=0.3 * u, max_steps=min(4, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))