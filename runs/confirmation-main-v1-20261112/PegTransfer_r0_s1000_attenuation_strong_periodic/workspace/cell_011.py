if not s.terminated and (not s.truncated) and (s.steps_left > 0):
    destination = s.place_point
    lateral_error = math.sqrt((s.tip_pos[0] - destination[0]) ** 2 + (s.tip_pos[1] - destination[1]) ** 2)
    if s.holding and lateral_error < 0.01:
        print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))