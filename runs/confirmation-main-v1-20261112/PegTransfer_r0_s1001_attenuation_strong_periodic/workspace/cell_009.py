if not s.terminated and (not s.truncated) and s.holding:
    destination = list(s.place_point if s.place_point is not None else s.desired_goal)
    travel_budget = s.steps_left - 6
    if travel_budget > 0:
        print(robo.move_to([destination[0], destination[1], transport_z], gripper=-1, step_clip=0.8 * u, max_steps=travel_budget))
else:
    print('Transport skipped: episode ended or lift did not establish a grasp.')