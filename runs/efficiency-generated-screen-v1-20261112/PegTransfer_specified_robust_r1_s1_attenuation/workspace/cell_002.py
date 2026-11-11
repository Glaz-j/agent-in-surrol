def transfer_block():
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 22:
                return
            jaws(False, 2)
        s = robo.state()
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        yaw = aligned_yaw(s)
        # Freeze the resting grasp height; never add lift to a lifted reading.
        high = g[2] + 3.5 * u
        hover = [g[0], g[1], g[2] + 1.2 * u]
        arrived = travel(hover, 1.0, 1.0 * u, 0.04 * u,
                         reserve=23, yaw=yaw)
        print('approach', robo.state().step, arrived)
        if not active():
            return
        if not arrived:
            return
        # Refresh the pickup point after approach, including any physical motion.
        s = robo.state()
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        yaw = aligned_yaw(s)
        arrived = travel(g, 1.0, 0.3 * u, 0.02 * u,
                         reserve=18, yaw=yaw)
        if not active():
            return
        if not arrived:
            return
        jaws(True, 4)
        if not active():
            return
        lifted = travel([g[0], g[1], high], -1.0, 0.4 * u,
                        0.03 * u, reserve=2)
        s = robo.state()
        print('lift', s.step, lifted, s.holding)
        if not active():
            return
        if not s.holding:
            continue
        if not lifted:
            # Do not drag a block laterally before reaching clearance.
            return
        p = s.place_point
        if p is None:
            p = s.desired_goal
        destination = [p[0], p[1], high]
        arrived = travel(destination, -1.0, 0.8 * u, 0.02 * u,
                         reserve=1)
        s = robo.state()
        print('transport', s.step, arrived, s.holding)
        if not active():
            return
        if not arrived or not s.holding:
            return
        # Peg placement requires a drop from clearance, not a descent.
        jaws(False, 6)
        if not active():
            return
        print('settling', robo.state().step, robo.state().goal_dist)
        if robo.state().steps_left < 22:
            jaws(False, min(6, robo.state().steps_left))
            return

transfer_block()
s_final = robo.state()
print('native_success', s_final.success, 'steps', s_final.step,
      'steps_left', s_final.steps_left, 'goal_distance', s_final.goal_dist)
