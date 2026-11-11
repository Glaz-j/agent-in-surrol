if not s.terminated and (not s.truncated) and s.holding:
    destination = s.place_point if s.place_point is not None else s.desired_goal
    horizontal_error = math.sqrt((s.tip_pos[0] - destination[0]) ** 2 + (s.tip_pos[1] - destination[1]) ** 2)
    if horizontal_error <= 0.1 * u:
        print(robo.set_gripper(False, steps=min(6, s.steps_left)))
    else:
        print('Release withheld: tool has not reached the destination.')