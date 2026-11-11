if not s.terminated and (not s.truncated):
    if np.linalg.norm(np.array(s.tip_pos) - np.array(g)) > 0.02 * u:
        print('Align:', robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=min(8, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated) and (np.linalg.norm(np.array(s.tip_pos) - np.array(g)) <= 0.02 * u):
        print('Close:', robo.set_gripper(True, steps=min(4, s.steps_left)))