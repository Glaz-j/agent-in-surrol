def transfer_block():
    if not running():
        return
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.n_arms != 2 or s0.grasp_point is None or s1.grasp_point is None:
        print('Required bimanual grasp geometry is unavailable')
        return
    g0 = list(s0.grasp_point)
    g1 = list(s1.grasp_point)
    scale = s0.world_scale
    high = min(g1[2] + 3.0 * u, ceiling - 0.02 * u)
    span_y = g0[1] - g1[1]
    donor_y = max(-0.008 * scale, min(-0.002 * scale, -0.5 * span_y))
    predicted_y = g0[1] + donor_y - g1[1]
    hover0 = [g0[0], max(0.002 * scale, min(0.045 * scale, predicted_y)), ceiling]
    hover1 = [g1[0], g1[1], min(g1[2] + 2.0 * u, ceiling)]
    pair = robo.move_to_both(hover0, 1.0, hover1, 1.0,
                            target_angle0=grasp_yaw(s0),
                            target_angle1=grasp_yaw(s1),
                            step_clip=u, tol=0.06 * u,
                            max_steps=min(9, s0.steps_left))
    print('Parallel approach', pair.first.reached, pair.second.reached,
          'remaining', robo.state().steps_left)
    if not running():
        return
    if not pair.second.reached:
        if not precise('Donor hover correction', hover1, 1.0, 1, 1.0, 3):
            return
    if not precise('Donor vertical descent', g1, 1.0, 1, 0.5, 6):
        return
    jaws('Donor closes', True, 1, 3)
    if not running():
        return
    lifted = travel('Donor vertical lift', [g1[0], g1[1], high], -1.0, 1, 0.7, 6)
    if not running():
        return
    lifted_state = robo.state(1)
    if not lifted_state.holding:
        print('Acquisition failed: no attachment after lifting')
        return
    if lifted is None or (not lifted.reached and lifted_state.tip_pos[2] < high - 0.2 * u):
        print('Lift did not clear the transport height')
        return
    carry = [lifted_state.tip_pos[0], donor_y, high]
    if not precise('Donor carries to midline', carry, -1.0, 1, 0.7, 9):
        return
    if not running() or not robo.state(1).holding:
        print('Donor attachment lost during transport')
        return

    receiver = robo.state(0)
    if receiver.grasp_point is None:
        return
    handoff = list(receiver.grasp_point)
    if handoff[1] < -0.003 * scale or handoff[1] > 0.05 * scale:
        print('Live handoff point is outside the receiver workspace')
        return
    hover_z = min(ceiling, handoff[2] + 0.043 * scale)
    if hover_z < handoff[2] + 0.25 * u:
        print('Insufficient clearance for a vertical receiver approach')
        return
    receiver_hover = [handoff[0], handoff[1], hover_z]
    aligned = travel('Receiver lateral hover correction', receiver_hover, 1.0,
                     0, 1.0, 4, yaw=grasp_yaw(receiver))
    if aligned is None or not running():
        return
    if not aligned.reached:
        if not precise('Receiver hover refinement', receiver_hover, 1.0, 0, 1.0, 2):
            return
    latest = robo.state(0)
    if latest.grasp_point is None or not robo.state(1).holding:
        return
    updated = list(latest.grasp_point)
    lateral_shift = math.hypot(updated[0] - handoff[0], updated[1] - handoff[1])
    if lateral_shift > 0.04 * u:
        receiver_hover = [updated[0], updated[1], hover_z]
        if not precise('Receiver live hover adjustment', receiver_hover, 1.0, 0, 1.0, 2):
            return
    handoff = updated
    if not precise('Receiver vertical descent', handoff, 1.0, 0, 0.4, 5):
        return
    jaws('Receiver closes before donor release', True, 0, 3)
    if not running():
        return
    jaws('Donor releases', False, 1, 2)
    if not running():
        return
    if not robo.state(0).holding:
        jaws('Receiver attachment settling', True, 0, 1)
    if not running():
        return
    if not robo.state(0).holding:
        print('Handoff did not establish receiver attachment')
        return

    donor = robo.state(1)
    retreat = [donor.tip_pos[0], donor.tip_pos[1], ceiling]
    withdrawn = travel('Donor retreats upward', retreat, 1.0, 1, 1.0, 3)
    if not running():
        return
    if withdrawn is None or (not withdrawn.reached and robo.state(1).tip_pos[2] < donor.tip_pos[2] + 0.5 * u):
        print('Donor did not clear the delivery path')
        return
    receiver = robo.state(0)
    if not receiver.holding:
        print('Receiver attachment lost before delivery')
        return
    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    target = [destination[0], destination[1], receiver.tip_pos[2]]
    arrived = precise('Receiver carries above target peg', target, -1.0,
                      0, 0.7, 10, reserve=5)
    if not running():
        return
    if not arrived:
        print('Target transport position was not reached; retaining grip')
        return
    jaws('Release above peg and allow settling', False, 0, 6)
    if running():
        jaws('Additional gravity settling', False, 0, min(3, robo.state().steps_left))

transfer_block()
final_state = robo.state()
print('Native result:', 'success', final_state.success,
      'truncated', final_state.truncated, 'steps', final_state.step,
      'goal distance', final_state.goal_dist)