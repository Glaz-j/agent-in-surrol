def needle_pick():
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if not s.holding:
            if attempt > 0 and s.steps_left < 20:
                break
            if s.grasp_point is None:
                return
            g = list(s.grasp_point)
            yaw = nearest_grasp_yaw(s)
            hover = [g[0], g[1], g[2] + 1.0 * u]
            print('Approach', attempt + 1, 'remaining', s.steps_left)
            result = drive(hover, 1.0, 0.8 * u, 0.02 * u, 18, yaw)
            if not active():
                return
            if result is not None and not result.reached:
                # Finish positional alignment without insisting on rotation at a stalled pose.
                result = drive(hover, 1.0, 0.6 * u, 0.02 * u, 5)
                if not active():
                    return
                if result is None or not result.reached:
                    continue
            s = robo.state()
            if s.grasp_point is None:
                return
            g = list(s.grasp_point)
            yaw = nearest_grasp_yaw(s)
            before = distance(s.tip_pos, g)
            result = drive(g, 1.0, 0.3 * u, 0.02 * u, 10, yaw)
            if not active():
                return
            if result is not None and not result.reached:
                now = distance(robo.state().tip_pos, g)
                if now < before - 0.01 * u:
                    result = drive(g, 1.0, 0.3 * u, 0.02 * u, 5, yaw)
                if not active():
                    return
                if result is None or not result.reached:
                    continue
            print('Close', robo.state().step)
            jaw(True, 4)
            if not active():
                return
            # Preserve the pre-grasp height. Do not add clearance to a rising grasp link.
            lift = [g[0], g[1], g[2] + 1.2 * u]
            result = drive(lift, -1.0, 0.4 * u, 0.02 * u, 8)
            if not active():
                return
            s = robo.state()
            if not s.holding:
                # An incompletely lifted but contacted needle may still need vertical clearance.
                if s.jaw_opening > 0.05:
                    lift[2] = g[2] + 1.8 * u
                    drive(lift, -1.0, 0.4 * u, 0.02 * u, 5)
                if not active():
                    return
                s = robo.state()
            print('Lift verified', s.holding, 'step', s.step)
            if not s.holding:
                continue

        # The needle is now clear of the tray and rigidly attached. A rising diagonal
        # replaces the parent's full-height lift followed by a separate horizontal leg.
        for correction in range(5):
            if not active():
                return
            s = robo.state()
            if not s.holding:
                break
            target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]
                      for i in range(3)]
            previous_tip = s.tip_pos
            previous_error = s.goal_dist
            result = drive(target, -1.0, 0.4 * u, 0.02 * u, 8)
            if not active():
                return
            after = robo.state()
            print('Delivery', after.step, 'goal error', after.goal_dist,
                  'holding', after.holding)
            if not after.holding:
                break
            if distance(previous_tip, after.tip_pos) < 0.005 * u and after.goal_dist >= previous_error - 0.005 * u:
                # Advance physics once, maintaining the grasp, then recompute the actual error.
                jaw(True, 1)
        if not active():
            return
        if robo.state().holding:
            # Retain attachment and continue live error correction with the remaining horizon.
            for correction in range(8):
                if not active():
                    return
                s = robo.state()
                if not s.holding:
                    break
                target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]
                          for i in range(3)]
                result = drive(target, -1.0, 0.4 * u, 0.01 * u, 4)
                if not active():
                    return
                if result is not None and result.steps_used == 0:
                    jaw(True, 1)
            if robo.state().holding:
                return

needle_pick()
s = robo.state()
print('Native result:', 'success', s.success, 'steps', s.step,
      'remaining', s.steps_left, 'goal error', s.goal_dist)
