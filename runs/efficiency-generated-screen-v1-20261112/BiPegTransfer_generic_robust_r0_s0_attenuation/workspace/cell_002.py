def transfer():
    if not active():
        return
    acquired = False
    for attempt in range(2):
        s0 = robo.state(0)
        s1 = robo.state(1)
        if s1.holding:
            acquired = True
            break
        if attempt > 0:
            if s1.steps_left < 24:
                break
            jaws(False, 1, 2)
            if not active():
                return
            s0 = robo.state(0)
            s1 = robo.state(1)
        if s0.grasp_point is None or s1.grasp_point is None:
            print('Missing grasp geometry')
            return
        g = list(s1.grasp_point)
        high = min(ceiling - 0.10*u, g[2] + 3.0*u)
        donor_y = mid_y(s0, s1)
        receiver_hover = [s0.grasp_point[0],
                          s0.grasp_point[1] + donor_y - g[1],
                          min(ceiling, s0.grasp_point[2] + high - g[2] + 0.8*u)]
        receiver_hover[1] = max(0.0, receiver_hover[1])
        approach = [g[0], g[1], min(ceiling, g[2] + 1.2*u)]
        print('source approach', attempt)
        together(receiver_hover, 1.0, approach, 1.0, 1.0, 10,
                 aligned(s0), aligned(s1), tolerance=0.04)
        if not active():
            return
        s1 = robo.state(1)
        g = list(s1.grasp_point)
        high = min(ceiling - 0.10*u, g[2] + 3.0*u)
        r = go(g, 1.0, 1, 0.5, 6)
        if not active():
            return
        if not r.reached and r.final_dist > 0.30*u:
            r = go(robo.state(1).grasp_point, 1.0, 1, 0.3, 3)
            if not active():
                return
            if not r.reached and r.final_dist > 0.30*u:
                continue
        jaws(True, 1, 3)
        if not active():
            return
        # Vertical clearance is established before any loaded lateral travel.
        t = robo.state(1).tip_pos
        go([t[0], t[1], high], -1.0, 1, 0.9, 7, tolerance=0.04)
        if not active():
            return
        acquired = robo.state(1).holding
        print('source holding', acquired)
        if acquired:
            break
    if not acquired or not active():
        print('Source grasp not acquired')
        return

    # Predict the receiver's grasp location from the current link separation.
    # Both arms travel during this phase; remeasure once the bar has settled.
    s0 = robo.state(0)
    s1 = robo.state(1)
    donor_y = mid_y(s0, s1)
    carry = [s1.tip_pos[0], donor_y, s1.tip_pos[2]]
    shift_y = donor_y - s1.tip_pos[1]
    receiver_hover = [s0.grasp_point[0],
                      max(0.0, s0.grasp_point[1] + shift_y),
                      min(ceiling, s0.grasp_point[2] + 0.8*u)]
    print('carry to handoff')
    pair = together(receiver_hover, 1.0, carry, -1.0, 0.7, 10,
                    aligned(s0), tolerance=0.04)
    if not active():
        return
    if not robo.state(1).holding:
        print('Donor lost grasp during carry')
        return
    if not pair.second.reached:
        go(carry, -1.0, 1, 0.5, 3, tolerance=0.04)
    if not active():
        return

    # Approach from above, never insert open receiver jaws sideways at bar height.
    receiver_closed = False
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 12 or not robo.state(1).holding:
                break
            jaws(False, 0, 2)
        if not active():
            return
        s0 = robo.state(0)
        h = list(s0.grasp_point)
        hover = [h[0], h[1], min(ceiling, max(s0.tip_pos[2], h[2] + 0.7*u))]
        r = go(hover, 1.0, 0, 1.0, 4, tolerance=0.03, yaw=aligned(s0))
        if not active():
            return
        if not r.reached and r.final_dist > 0.12*u:
            print('Receiver hover obstructed')
            return
        h = list(robo.state(0).grasp_point)
        r = go(h, 1.0, 0, 0.4, 5)
        if not active():
            return
        if not r.reached and r.final_dist > 0.20*u:
            continue
        grip = jaws(True, 0, 3)
        if not active():
            return
        receiver_closed = grip.jaws_blocked
        if receiver_closed:
            break
    if not receiver_closed:
        print('Receiver contact not established; retaining donor grip')
        return

    # The receiving jaw closes BEFORE the donor opens.
    jaws(False, 1, 2)
    if not active():
        return
    s1 = robo.state(1)
    retreat = [s1.tip_pos[0], s1.tip_pos[1],
               min(ceiling, s1.tip_pos[2] + 0.9*u)]
    go(retreat, 1.0, 1, 1.0, 3, tolerance=0.04)
    if not active():
        return
    s0 = robo.state(0)
    if not s0.holding:
        # A marginal contact may need one more closed vertical lift to latch.
        go([s0.tip_pos[0], s0.tip_pos[1], min(ceiling, s0.tip_pos[2] + 0.3*u)],
           -1.0, 0, 0.4, 2)
        if not active():
            return
        s0 = robo.state(0)
        if not s0.holding:
            print('Handoff did not latch')
            return
    print('receiver holding', s0.holding)
    destination = s0.place_point if s0.place_point is not None else s0.desired_goal
    delivery = [destination[0], destination[1], s0.tip_pos[2]]
    r = go(delivery, -1.0, 0, 0.7, 10, tolerance=0.03)
    if not active():
        return
    if not r.reached:
        s0 = robo.state(0)
        if not s0.holding:
            print('Receiver lost grasp')
            return
        go(delivery, -1.0, 0, 0.5, max(1, s0.steps_left - 4), tolerance=0.03)
    if not active():
        return
    # Fixture task: release above the peg; do not descend into it.
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(6, robo.state().steps_left))

transfer()
s = robo.state()
print('native result', s.success, 'steps', s.step, 'remaining', s.steps_left,
      'goal distance', s.goal_dist)
