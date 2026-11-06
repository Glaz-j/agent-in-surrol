def transfer_block():
    s = robo.state()
    if not active():
        return
    if s.grasp_point is None or s.place_point is None:
        print('Required PegTransfer geometry is unavailable; no motion issued.')
        return

    u = 0.01 * s.world_scale
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    yaw = nearest_yaw(s)
    print('PegTransfer plan: aligned hover, exact descent, close, vertical lift, elevated carry, release.')
    print('Frozen grasp', g, 'transport height', high, 'remaining', s.steps_left)

    hover = travel('hover and align', [g[0], g[1], g[2] + 2.5 * u],
                   1.0, 1.0 * u, 13, reserve=30, angle=yaw,
                   tolerance=0.04 * u)
    if not active():
        return
    if hover is None or not hover.reached:
        print('Hover did not converge; refusing a blind descent.')
        return

    descent_angle = yaw if hover.angle_reached else None
    descent = travel('grasp descent', g, 1.0, 0.3 * u, 10,
                     reserve=23, angle=descent_angle)
    if not active():
        return
    if descent is None or not descent.reached:
        print('Exact grasp point not reached; refusing to close away from the object.')
        return

    jaws(True, 4)
    if not active():
        return
    lift = travel('vertical lift', [g[0], g[1], high], -1.0,
                  0.4 * u, 10, reserve=12)
    if not active():
        return
    lifted = robo.state()
    print('Post-lift attachment', lifted.holding)
    if not lifted.holding:
        print('Grasp did not attach after lifting; no unverified transport.')
        return
    if lift is None or not lift.reached:
        print('Lift incomplete; checking actual clearance before transport.')
        if lifted.tip_pos[2] < g[2] + 3.0 * u:
            return
        high = min(high, lifted.tip_pos[2])

    p = lifted.place_point
    if p is None:
        return
    carry = travel('carry above target peg', [p[0], p[1], high],
                   -1.0, 0.8 * u, 50, reserve=6)
    if not active():
        return
    if carry is None or not carry.reached:
        print('Transport did not reach the release point; not releasing off target.')
        return
    if not robo.state().holding:
        print('Attachment was lost during transport.')
        return

    # PegTransfer requires a drop from clearance height, not a descent onto the peg.
    jaws(False, 6)
    if active():
        # Extra open-jaw steps allow gravity to finish settling without moving the tool.
        jaws(False, min(6, robo.state().steps_left))


transfer_block()
final_state = robo.state()
print('Native outcome:', 'success', final_state.success,
      'truncated', final_state.truncated, 'steps', final_state.step,
      'goal distance', final_state.goal_dist)
