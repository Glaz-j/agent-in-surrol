def perform_pick():
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if s.holding:
            break
        if s.grasp_point is None:
            return
        if attempt > 0:
            if s.steps_left < 14:
                return
            jaws(False, 2)
            if not active():
                return
            s = robo.state()
        g = list(s.grasp_point)
        yaw = aligned_yaw(s)
        # This lower hover still leaves a vertical, slow final approach.
        hover = [g[0], g[1], g[2] + 1.2*u]
        result = motion('hover and align', hover, 1, 1.0, 16, 0.04, yaw)
        if not active():
            return
        if not result.reached:
            result = motion('complete hover', hover, 1, 0.8, 5, 0.04, yaw)
            if not active():
                return
            if not result.reached:
                continue
        if not result.angle_reached and abs(result.angle_error) > 0.20:
            # A different pose, rather than repeated rotation at a stalled pose.
            higher = [g[0], g[1], g[2] + 2.0*u]
            motion('alignment clearance', higher, 1, 0.8, 6, 0.04, yaw)
            if not active():
                return
        s = robo.state()
        g = list(s.grasp_point)
        yaw = aligned_yaw(s)
        result = motion('precise vertical descent', g, 1, 0.3, 12, 0.02, yaw)
        if not active():
            return
        if not result.reached:
            result = motion('finish precise approach', list(robo.state().grasp_point),
                            1, 0.3, 4, 0.02)
            if not active():
                return
            if not result.reached:
                continue
        # Freeze the resting height before grasping; never add lift to a moving link.
        s = robo.state()
        resting_z = s.grasp_point[2]
        high = max(resting_z + 1.2*u,
                   s.desired_goal[2] + s.tip_pos[2] - s.achieved_goal[2])
        jaws(True, 4)
        if not active():
            return
        s = robo.state()
        result = motion('straight lift', [s.tip_pos[0], s.tip_pos[1], high],
                        -1, 0.4, 15, 0.04)
        if not active():
            return
        s = robo.state()
        if s.holding:
            if s.tip_pos[2] < resting_z + 0.7*u:
                motion('complete tray clearance', [s.tip_pos[0], s.tip_pos[1], high],
                       -1, 0.4, 6, 0.04)
                if not active():
                    return
                if robo.state().tip_pos[2] < resting_z + 0.7*u:
                    return
            break
        print('Lift did not acquire needle; remaining', s.steps_left)

    if not active() or not robo.state().holding:
        return
    # Translate only after lifting clear. The observed offset accounts for
    # imperfect seating of the needle inside the closed jaws.
    s = robo.state()
    target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i] for i in range(3)]
    result = motion('clearance transport', [target[0], target[1], s.tip_pos[2]],
                    -1, 0.4, 16, 0.04)
    for correction in range(4):
        if not active():
            return
        s = robo.state()
        if not s.holding:
            print('Needle lost during delivery')
            return
        target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i] for i in range(3)]
        result = motion('tracked-point correction', target, -1, 0.4, 8, 0.01)
        if not active():
            return
        if result.steps_used == 0:
            # Keep the needle supported while allowing the native predicate
            # and any delayed physical motion another simulator step.
            jaws(True, 1)

perform_pick()
s = robo.state()
print('Native outcome:', s.success, 'steps:', s.step,
      'remaining:', s.steps_left, 'goal distance:', s.goal_dist)
