if not s.terminated and (not s.truncated) and (not s.holding):
    p = np.array(s.tip_pos, dtype=float)
    p[2] = max(p[2], s.grasp_point[2] + 2 * u)
    print('Retry lift:', robo.move_to(p.tolist(), gripper=-1, step_clip=0.7 * u, max_steps=min(4, s.steps_left)))