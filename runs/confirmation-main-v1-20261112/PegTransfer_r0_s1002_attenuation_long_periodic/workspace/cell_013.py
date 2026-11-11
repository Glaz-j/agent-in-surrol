if not s.terminated and (not s.truncated) and s.holding:
    p = s.place_point
    planar_error = ((s.tip_pos[0] - p[0]) ** 2 + (s.tip_pos[1] - p[1]) ** 2) ** 0.5
    if planar_error > 0.005 and s.steps_left > 6:
        print('Final alignment:', robo.move_to([p[0], p[1], s.tip_pos[2]], gripper=-1, step_clip=0.4 * u, max_steps=s.steps_left - 6))
    s = robo.state()
    p = s.place_point
    planar_error = ((s.tip_pos[0] - p[0]) ** 2 + (s.tip_pos[1] - p[1]) ** 2) ** 0.5
    if not s.terminated and (not s.truncated) and (planar_error < 0.01):
        print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))