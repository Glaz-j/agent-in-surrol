if not s.terminated and (not s.truncated) and s.holding:
    destination = s.place_point if s.place_point is not None else s.desired_goal
    lateral_error = ((s.tip_pos[0] - destination[0]) ** 2 + (s.tip_pos[1] - destination[1]) ** 2) ** 0.5
    if lateral_error < 0.005 * s.world_scale and s.steps_left > 0:
        print(robo.set_gripper(False, steps=min(6, s.steps_left)))