def transfer_block():
    a = robo.state(0)
    b = robo.state(1)
    if not running():
        return
    if a.n_arms != 2 or a.grasp_point is None or b.grasp_point is None:
        print('BiPegTransfer requires two public grasp points.')
        return
    scale = a.world_scale
    unit = 0.01 * scale
    ceiling = 0.745 * scale
    middle_y = -0.5 * unit
    high = min(b.grasp_point[2] + 3.0 * unit, ceiling)

    # Keep the source grasp and its lift height paired; never add lift
    # clearance to a grasp point that has already risen with the block.
    for attempt in range(2):
        if not running() or robo.state(1).holding:
            break
        a = robo.state(0)
        b = robo.state(1)
        g = list(b.grasp_point)
        high = min(g[2] + 3.0 * unit, ceiling)
        source_hover = [g[0], g[1], min(g[2] + 1.2 * unit, ceiling)]
        if attempt == 0:
            projected_y = a.grasp_point[1] + middle_y - g[1]
            projected_y = max(0.04 * unit, min(0.05 * scale, projected_y))
            receiver_hover = [a.grasp_point[0], projected_y, ceiling]
            rotation0 = None
            if a.object_yaw is not None:
                rotation0 = a.object_yaw + math.pi
            pair_result = robo.move_to_both(
                receiver_hover, 1.0, source_hover, 1.0,
                target_angle0=rotation0, target_angle1=b.object_yaw,
                step_clip=unit, tol=0.02 * unit,
                max_steps=min(12, b.steps_left))
            if running() and not pair_result.second.reached:
                tip_move(source_hover, 1.0, 1, unit, 4)
        else:
            # Reopening occurs during the empty-handed return, not in a
            # separate idle gripper operation.
            tip_move(source_hover, 1.0, 1, unit, 8, b.object_yaw)
        if not running():
            return
        descent = tip_move(g, 1.0, 1, 0.5 * unit, 6)
        if not running():
            return
        if descent is not None and not descent.reached and descent.final_dist > 0.3 * unit:
            g = list(robo.state(1).grasp_point)
            high = min(g[2] + 3.0 * unit, ceiling)
            descent = tip_move(g, 1.0, 1, 0.3 * unit, 3)
        if not running():
            return
        if descent is not None and descent.final_dist > 0.3 * unit:
            phase('source approach incomplete; replanning')
            continue
        jaw_command(True, 1, 3)
        tip_move([g[0], g[1], high], -1.0, 1, 0.7 * unit, 7)
        phase('source lift')
    if not running():
        return
    if not robo.state(1).holding:
        phase('source grasp not acquired after retry')
        return

    b = robo.state(1)
    carry_target = [b.tip_pos[0], middle_y, high]
    carried = tip_move(carry_target, -1.0, 1, 0.7 * unit, 12,
                       tolerance=0.04 * unit)
    if not running():
        return
    if carried is not None and not carried.reached and robo.state(1).holding:
        tip_move(carry_target, -1.0, 1, 0.7 * unit, 3)
    if not running():
        return
    if not robo.state(1).holding:
        phase('donor lost grasp during carry')
        return

    # Re-read after carry: the bar may have slid within the donor jaws.
    # If necessary, bring the receiving link inside arm 0's workspace.
    a = robo.state(0)
    b = robo.state(1)
    if a.grasp_point[1] < -0.2 * unit or a.grasp_point[1] > 0.05 * scale:
        correction_y = b.tip_pos[1] + 0.32 * unit - a.grasp_point[1]
        correction_y = max(-0.05 * scale, min(-0.02 * unit, correction_y))
        tip_move([b.tip_pos[0], correction_y, b.tip_pos[2]],
                 -1.0, 1, 0.5 * unit, 5)
    if not running():
        return

    contact_ok = False
    for attempt in range(2):
        if not running():
            return
        a = robo.state(0)
        handoff = list(a.grasp_point)
        rotation0 = None
        if a.object_yaw is not None:
            rotation0 = a.object_yaw + math.pi
        # All lateral adjustment happens above the held block.
        hover = [handoff[0], handoff[1], ceiling]
        hovered = tip_move(hover, 1.0, 0, unit, 8, rotation0)
        if not running():
            return
        if hovered is not None and not hovered.reached:
            hovered = tip_move(hover, 1.0, 0, unit, 3)
        if not running():
            return
        if hovered is not None and hovered.final_dist > 0.2 * unit:
            phase('receiver hover blocked')
            return
        handoff = list(robo.state(0).grasp_point)
        descended = tip_move(handoff, 1.0, 0, 0.4 * unit, 6)
        if not running():
            return
        if descended is not None and descended.final_dist > 0.3 * unit:
            continue
        closed = jaw_command(True, 0, 3)
        if not running():
            return
        if closed is not None and closed.jaws_blocked:
            contact_ok = True
            break
        phase('receiver contact retry')
    if not contact_ok or not running():
        return

    # New jaw is already closed. Open the donor WHILE retreating upward;
    # never move the receiver laterally while the donor is still nearby.
    b = robo.state(1)
    retreat = [b.tip_pos[0], b.tip_pos[1], ceiling]
    if ceiling - b.tip_pos[2] > 0.02 * unit:
        tip_move(retreat, 1.0, 1, unit, 4)
    else:
        jaw_command(False, 1, 1)
    if not running():
        return
    # A zero-step move cannot issue a jaw command. Also allow the grasp
    # callback one stationary step if ownership has not switched yet.
    if robo.state(1).jaw_opening < 0.5:
        jaw_command(False, 1, 1)
    if running() and not robo.state(0).holding:
        jaw_command(True, 0, 2)
    phase('handoff')
    if not running():
        return
    if not robo.state(0).holding:
        phase('receiver ownership not established')
        return

    # The native predicate tracks the block base. Translate the measured
    # base to the peg XY, preserving the safe handoff height and closed jaw.
    a = robo.state(0)
    destination = a.place_point
    if destination is None:
        destination = a.desired_goal
    if a.object_pos is not None:
        delivery = [a.tip_pos[0] + a.desired_goal[0] - a.object_pos[0],
                    a.tip_pos[1] + a.desired_goal[1] - a.object_pos[1],
                    a.tip_pos[2]]
    else:
        delivery = [destination[0], destination[1], a.tip_pos[2]]
    tip_move(delivery, -1.0, 0, 0.7 * unit, 12)
    if not running():
        return
    a = robo.state(0)
    if a.holding and a.object_pos is not None:
        error_x = a.desired_goal[0] - a.object_pos[0]
        error_y = a.desired_goal[1] - a.object_pos[1]
        if math.hypot(error_x, error_y) > 0.2 * unit and a.steps_left > 2:
            tip_move([a.tip_pos[0] + error_x, a.tip_pos[1] + error_y,
                      a.tip_pos[2]], -1.0, 0, 0.5 * unit,
                     min(5, a.steps_left - 2))
    phase('delivery')
    # Do not descend onto the peg. Let the block settle from carry height.
    jaw_command(False, 0, 6)
    if running():
        a = robo.state(0)
        tip_move([a.tip_pos[0], a.tip_pos[1], ceiling], 1.0, 0, unit, 3)
        jaw_command(False, 0, 6)
    phase('native final state')

transfer_block()
