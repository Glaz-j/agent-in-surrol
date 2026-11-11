if not (s_now.terminated or s_now.truncated) and s_now.holding:
    destination = tuple(s_now.place_point or s_now.desired_goal)
    travel_budget = s_now.steps_left - 6
    if travel_budget > 0:
        print('Transport:', robo.move_to([destination[0], destination[1], carry_z], gripper=-1, step_clip=0.8 * u_now, max_steps=travel_budget))
    s_now = robo.state()
    planar_error = math.hypot(s_now.tip_pos[0] - destination[0], s_now.tip_pos[1] - destination[1])
    if not (s_now.terminated or s_now.truncated) and planar_error < 0.01:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s_now.steps_left)))
else:
    print('Transport skipped: episode ended or lift did not establish a grasp.')