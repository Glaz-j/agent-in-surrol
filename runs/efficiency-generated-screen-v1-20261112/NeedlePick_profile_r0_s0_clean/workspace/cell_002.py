def perform_pick():
    for attempt in range(3):
        if not running():
            return
        observation = robo.state()
        if not observation.holding:
            if observation.grasp_point is None:
                return
            grasp = list(observation.grasp_point)
            yaw = nearest_grasp_yaw(observation)
            hover_height = (1.0 if attempt == 0 else 1.5) * unit
            hover = [grasp[0], grasp[1], grasp[2] + hover_height]
            approach = motion('hover and align', hover, 1.0, unit,
                              0.03 * unit, 16, yaw)
            if not running():
                return
            if approach is None or not approach.reached:
                continue

            observation = robo.state()
            grasp = list(observation.grasp_point)
            yaw = nearest_grasp_yaw(observation)
            descent = motion('precise grasp descent', grasp, 1.0,
                             0.3 * unit, 0.02 * unit, 12, yaw)
            if not running():
                return
            if descent is None or not descent.reached:
                continue
            if not descent.angle_reached and abs(descent.angle_error) > 0.20:
                continue

            jaw_command(True, 4)
            if not running():
                return
            lift_target = [grasp[0], grasp[1], grasp[2] + unit]
            motion('vertical attachment lift', lift_target, -1.0,
                   0.4 * unit, 0.02 * unit, 7)
            if not running():
                return
            if not robo.state().holding:
                # Some contact geometries need more clearance before attachment.
                observation = robo.state()
                extra_lift = [observation.tip_pos[0], observation.tip_pos[1],
                              grasp[2] + 1.6 * unit]
                motion('additional vertical clearance', extra_lift, -1.0,
                       0.4 * unit, 0.02 * unit, 5)
            if not running():
                return
            if not robo.state().holding:
                print('Grasp not attached; re-observe and retry while budget remains')
                continue

        # Lateral transport starts only after a measured, clear-of-tray attachment.
        # Correct the actual tracked needle point, not an assumed tip/object offset.
        for correction in range(4):
            if not running():
                return
            observation = robo.state()
            if not observation.holding:
                break
            destination = [observation.tip_pos[i] + observation.desired_goal[i]
                           - observation.achieved_goal[i] for i in range(3)]
            previous_distance = observation.goal_dist
            delivery = motion('elevated goal transport', destination, -1.0,
                              0.4 * unit, 0.02 * unit, 12)
            if not running():
                return
            latest = robo.state()
            if not latest.holding:
                break
            if delivery is not None and delivery.reached:
                # Keep the grasp; this is a suspended-needle goal, not a drop task.
                jaw_command(True, 1)
            elif latest.goal_dist >= previous_distance - 0.02 * unit:
                # Re-plan a stalled diagonal as a vertical rise followed by transport.
                clearance = [latest.tip_pos[0], latest.tip_pos[1],
                             max(latest.tip_pos[2], destination[2])]
                motion('vertical transport recovery', clearance, -1.0,
                       0.4 * unit, 0.02 * unit, 6)

perform_pick()
