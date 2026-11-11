def transfer_block():
    high = None
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if s.holding:
            high = s.tip_pos[2]
            break
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * s.world_scale)
        hover = [g[0], g[1], g[2] + 1.5 * u]
        yaw = nearest_grasp_angle(s)
        if attempt > 0:
            p = s.place_point if s.place_point is not None else s.desired_goal
            transport_steps = int(math.ceil(math.hypot(p[0] - g[0], p[1] - g[1]) / (0.8 * u))) + 1
            approach_steps = int(math.ceil(distance(s.tip_pos, hover) / u)) + 1
            if s.steps_left < approach_steps + 5 + 4 + 9 + transport_steps + 6:
                print('Insufficient budget for a complete second pickup', s.steps_left)
                return
        result = drive(hover, 1.0, u, 0.04 * u, 20, yaw)
        print('Approach', result)
        if not active():
            return
        if result is None:
            return
        if not result.reached:
            result = drive(hover, 1.0, u, 0.04 * u, 4)
            if not active():
                return
            if result is None or not result.reached:
                continue
        result = drive(g, 1.0, 0.3 * u, 0.02 * u, 9, yaw)
        print('Grasp descent', result)
        if not active():
            return
        if result is None or not result.reached:
            continue
        print('Close', grip_command(True, 4))
        if not active():
            return
        result = drive([g[0], g[1], high], -1.0, 0.4 * u, 0.02 * u, 12)
        print('Vertical lift', result, 'holding', robo.state().holding)
        if not active():
            return
        if robo.state().holding:
            if result is not None and not result.reached:
                result = drive([g[0], g[1], high], -1.0, 0.4 * u, 0.04 * u, 3)
                if not active():
                    return
                if result is None or not result.reached:
                    return
            break
    if not active():
        return
    s = robo.state()
    if not s.holding or high is None:
        print('Pickup not confirmed; no empty-handed delivery')
        return
    p = s.place_point if s.place_point is not None else s.desired_goal
    destination = [p[0], p[1], high]
    result = drive(destination, -1.0, 0.8 * u, 0.02 * u, s.steps_left - 6)
    print('Elevated transport', result)
    if not active():
        return
    if not robo.state().holding:
        print('Grip lost during transport')
        return
    if result is None or not result.reached:
        result = drive(destination, -1.0, 0.8 * u, 0.02 * u, robo.state().steps_left - 3)
        print('Transport completion', result)
        if not active():
            return
    s = robo.state()
    if not s.holding:
        return
    if result is None or (not result.reached and distance(s.tip_pos, destination) > 0.04 * u):
        print('Not over target peg; refusing premature release', s.steps_left)
        return
    print('Release above peg', grip_command(False, 6))
    while active():
        print('Allow settling', grip_command(False, 2))

transfer_block()