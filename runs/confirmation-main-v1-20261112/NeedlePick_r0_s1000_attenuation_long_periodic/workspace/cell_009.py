if not s.terminated and (not s.truncated) and (not s.holding):
    g = np.array(s.grasp_point, dtype=float)
    print('Final closing approach:', robo.move_to(g.tolist(), gripper=-1, step_clip=0.3 * u, max_steps=min(2, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Close:', robo.set_gripper(True, steps=min(2, s.steps_left)))