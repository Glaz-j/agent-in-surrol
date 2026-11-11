if not s.terminated and (not s.truncated):
    if np.linalg.norm(np.array(s.tip_pos) - g) > 0.005:
        print('Short closing approach:', robo.move_to(g.tolist(), gripper=-1, step_clip=0.3 * u, max_steps=min(3, s.steps_left)))