if s.holding and (not (s.terminated or s.truncated)):
    place = np.array(s.place_point, dtype=float)
    target = [float(place[0]), float(place[1]), high]
    budget = max(1, s.steps_left - 5)
    result = robo.move_to(target, gripper=-1, step_clip=u, max_steps=budget)
    print('Transport:', result)
    s = robo.state()
    if result.reached and (not (s.terminated or s.truncated)):
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))