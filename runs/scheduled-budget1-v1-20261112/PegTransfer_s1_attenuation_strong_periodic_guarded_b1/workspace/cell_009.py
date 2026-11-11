if not s.terminated and (not s.truncated) and s.holding:
    destination = tuple(s.place_point)
    available = s.steps_left - 6
    if available > 0:
        print('Transport:', robo.move_to([destination[0], destination[1], transport_z], gripper=-1, step_clip=0.8 * u, max_steps=available))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        xy_error = math.hypot(s.tip_pos[0] - destination[0], s.tip_pos[1] - destination[1])
        if xy_error > 0.005 and s.steps_left > 3:
            print('Complete transport:', robo.move_to([destination[0], destination[1], transport_z], gripper=-1, step_clip=u, max_steps=s.steps_left - 3))
        s = robo.state()
        if not s.terminated and (not s.truncated) and (math.hypot(s.tip_pos[0] - destination[0], s.tip_pos[1] - destination[1]) < 0.01):
            print('Release above peg:', robo.set_gripper(False, steps=min(6, s.steps_left)))