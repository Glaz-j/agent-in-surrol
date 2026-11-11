if not s.terminated and (not s.truncated) and (not s.holding):
    g = np.array(s.grasp_point)
    print('Closing descent:', robo.move_to(g.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=min(3, s.steps_left)))