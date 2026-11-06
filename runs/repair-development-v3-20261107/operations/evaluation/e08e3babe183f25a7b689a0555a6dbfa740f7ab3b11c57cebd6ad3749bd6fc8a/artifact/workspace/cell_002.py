def transfer_block():
    a = robo.state(0)
    b = robo.state(1)
    if not running() or a.grasp_point is None or b.grasp_point is None:
        return
    u = 0.01 * a.world_scale
    ceiling = 0.745 * a.world_scale
    exact = 0.01 * u
    mid_y = -0.5 * u
    g = list(b.grasp_point)
    high = min(g[2] + 3.0 * u, ceiling - 0.4 * u)
    predicted_y = a.grasp_point[1] + mid_y - g[1]
    hover0 = [a.grasp_point[0], max(0.0, min(4.8*u, predicted_y)), ceiling]
    hover1 = [g[0], g[1], min(g[2] + 2.0*u, ceiling)]
    pair = together(hover0, 1.0, hover1, 1.0,
                    a.object_yaw + math.pi, b.object_yaw, u, 10)
    log_phase('parallel approach')
    if pair is None or not running():
        return
    if not pair.second.reached:
        m = travel(hover1, 1.0, 1, u, 2, robo.state(1).object_yaw)
        if m is None or not m.reached:
            return

    acquired = False
    for attempt in range(2):
        if not running():
            return
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(g[2] + 3.0*u, ceiling - 0.4*u)
        if attempt == 1:
            if b.steps_left < 27:
                print('Insufficient budget for source recovery')
                return
            retry_hover = [g[0], g[1], min(g[2] + 0.5*u, ceiling)]
            m = travel(retry_hover, 1.0, 1, u, 4, b.object_yaw)
            if m is None or not m.reached or not running():
                return
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(g[2] + 3.0*u, ceiling - 0.4*u)
        m = travel(g, 1.0, 1, 0.4*u, 7, b.object_yaw, exact)
        if m is None or not running():
            return
        if not m.reached:
            b = robo.state(1)
            g = list(b.grasp_point)
            m = travel(g, 1.0, 1, 0.3*u, 2, b.object_yaw, exact)
            if m is None or not m.reached or not running():
                print('Source approach did not converge')
                return
        jaws(True, 1, 3)
        if not running():
            return
        m = travel([g[0], g[1], high], -1.0, 1, 0.7*u, 6)
        log_phase('source lift')
        if not running():
            return
        acquired = robo.state(1).holding
        if acquired:
            if m is None or not m.reached:
                print('Lift clearance not reached')
                return
            break
    if not acquired:
        print('Source grasp not acquired; no empty transfer')
        return

    a = robo.state(0)
    b = robo.state(1)
    carry1 = [b.tip_pos[0], mid_y, high]
    predicted0 = [a.grasp_point[0],
                  max(0.0, min(4.8*u, a.grasp_point[1] + mid_y - b.tip_pos[1])),
                  ceiling]
    pair = together(predicted0, 1.0, carry1, -1.0,
                    a.object_yaw + math.pi, None, 0.7*u, 9)
    log_phase('midline carry')
    if pair is None or not running() or not robo.state(1).holding:
        return
    if not pair.second.reached:
        print('Midline carry did not converge')
        return

    a = robo.state(0)
    hand = list(a.grasp_point)
    m = travel([hand[0], hand[1], ceiling], 1.0, 0, u, 4,
               a.object_yaw + math.pi)
    if m is None or not m.reached or not running():
        return
    a = robo.state(0)
    hand = list(a.grasp_point)
    m = travel(hand, 1.0, 0, 0.4*u, 4, precision=exact)
    if m is None or not m.reached or not running():
        print('Receiver approach did not converge')
        return
    if not robo.state(1).holding:
        print('Donor lost ownership before handoff')
        return
    jaws(True, 0, 3)
    if not running():
        return
    jaws(False, 1, 1)
    if not running():
        return
    b = robo.state(1)
    m = travel([b.tip_pos[0], b.tip_pos[1], ceiling], 1.0, 1, u, 2)
    if not running():
        return
    if not robo.state(0).holding:
        jaws(True, 0, 1)
    log_phase('handoff and upward donor retreat')
    if not running() or not robo.state(0).holding:
        print('Receiver ownership not confirmed')
        return
    if m is None or not m.reached:
        print('Donor clearance not reached')
        return

    a = robo.state(0)
    dest = a.place_point
    if dest is None:
        dest = a.desired_goal
    m = travel([dest[0], dest[1], a.tip_pos[2]], -1.0, 0,
               0.7*u, 12, reserve=2)
    log_phase('delivery at carry height')
    if m is None or not running() or not robo.state(0).holding:
        return
    if not m.reached:
        print('Delivery did not converge; retaining block')
        return
    a = robo.state(0)
    dx = a.desired_goal[0] - a.achieved_goal[0]
    dy = a.desired_goal[1] - a.achieved_goal[1]
    if math.hypot(dx, dy) > 0.2*u and a.steps_left >= 4:
        corrected = [a.tip_pos[0] + dx, a.tip_pos[1] + dy, a.tip_pos[2]]
        m = travel(corrected, -1.0, 0, 0.4*u, 3, reserve=2)
        if m is None or not running() or not robo.state(0).holding:
            return
        if not m.reached:
            return
    jaws(False, 0, 6)
    log_phase('release and settle')

transfer_block()
result = robo.state()
print('Native outcome:', result.success, 'steps:', result.step,
      'remaining:', result.steps_left, 'goal distance:', result.goal_dist)
