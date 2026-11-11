def transfer_block():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    precise = 0.02 * u
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if s.grasp_point is None:
            print('No public grasp point available')
            return
        g = list(s.grasp_point)
        angle = nearest_yaw(s)
        if not s.holding:
            # A shorter vertical approach still keeps lateral travel above the block.
            hover = [g[0], g[1], g[2] + 1.5 * u]
            arrival = travel('hover and align', hover, 1.0, 1.0 * u,
                             0.04 * u, angle)
            if not active():
                return
            if arrival is None or not arrival.reached:
                print('Hover not reached; refusing a lateral grasp descent')
                return
            s = robo.state()
            g = list(s.grasp_point)
            # Freeze the pre-grasp height; the grasp link rises after pickup.
            high = min(g[2] + 3.5 * u, 0.745 * s.world_scale)
            arrival = travel('precise grasp descent', g, 1.0, 0.3 * u,
                             precise, angle)
            if not active():
                return
            if arrival is None or not arrival.reached:
                print('Grasp position not reached')
                return
            jaw(True, 4)
            if not active():
                return
            # Keep the actual attained x/y to make the initial lift vertical.
            at_grasp = robo.state()
            lift_target = [at_grasp.tip_pos[0], at_grasp.tip_pos[1], high]
            lifted = travel('vertical lift', lift_target, -1.0, 0.4 * u,
                            precise)
            if not active():
                return
            s = robo.state()
            if not s.holding:
                print('Lift did not establish a grasp', 'remaining', s.steps_left)
                if attempt == 0 and s.steps_left >= 20:
                    jaw(False, 2)
                    continue
                return
            if lifted is None or not lifted.reached:
                print('Clearance height not reached; keeping the block gripped')
                return
        else:
            # Recovery can begin with an already attached object.
            high = s.tip_pos[2]

        s = robo.state()
        p = s.place_point if s.place_point is not None else s.desired_goal
        transport = [p[0], p[1], high]
        # Unlike the parent, a long carry is not arbitrarily limited to nine steps.
        arrived = travel('carry above target peg', transport, -1.0,
                         0.8 * u, precise, reserve=2)
        if not active():
            return
        s = robo.state()
        if not s.holding:
            print('Object lost during carry')
            if attempt == 0 and s.steps_left >= 20:
                jaw(False, 2)
                continue
            return
        if arrived is None or not arrived.reached:
            # Use any remaining corrective budget before considering release.
            arrived = travel('finish carry', transport, -1.0, 0.4 * u,
                             precise, reserve=1)
        if not active():
            return
        s = robo.state()
        if arrived is None or not arrived.reached or not s.holding:
            print('Placement not verified; no premature release')
            return
        # PegTransfer settles onto the fixture from transport height.
        # Do not descend onto the peg and do not substitute desired_goal for place_point.
        jaw(False, 6)
        if not active():
            return
        if robo.state().steps_left >= 1:
            jaw(False, min(4, robo.state().steps_left))
        if not active():
            return
        if attempt == 0 and robo.state().steps_left >= 20:
            print('Placement not successful; reacquiring from live geometry')
            continue
        return


transfer_block()
final_state = robo.state()
print('Native result:', 'success', final_state.success, 'steps', final_state.step,
      'remaining', final_state.steps_left, 'goal distance', final_state.goal_dist)