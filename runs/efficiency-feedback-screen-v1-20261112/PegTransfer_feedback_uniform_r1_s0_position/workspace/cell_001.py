import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(label, point, grip, speed, tolerance, limit, yaw=None, reserve=0):
    s = robo.state()
    count = min(limit, s.steps_left - reserve)
    if not active() or count <= 0:
        return None
    result = robo.move_to(list(point), gripper=grip, target_yaw=yaw,
                          step_clip=speed, tol=tolerance, max_steps=count)
    print(label, 'step', robo.state().step, 'reached', result.reached,
          'residual', result.final_dist)
    return result


def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaws', closed, 'step', robo.state().step,
              'holding', robo.state().holding)
        return result
    return None


def peg_transfer():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    precise = 0.02 * u
    high = initial.tip_pos[2]
    acquired = initial.holding

    for attempt in range(2):
        if not active() or acquired:
            break
        s = robo.state()
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        # Freeze the resting height before lifting; a held grasp link rises.
        high = min(g[2] + 3.5 * u, 0.745 * s.world_scale - 0.04 * u)
        yaw = None
        if s.object_yaw is not None:
            yaw = s.tip_euler[2] + ((s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
        hover = [g[0], g[1], g[2] + 1.5 * u]
        result = travel('hover and align', hover, 1.0, u, 0.04 * u, 20, yaw)
        if not active():
            return
        if result is not None and not result.reached:
            result = travel('finish hover', hover, 1.0, u, precise, 5, yaw)
        if not active():
            return
        if result is None or not result.reached:
            # Do not descend diagonally from an unfinished lateral approach.
            if attempt == 0 and robo.state().steps_left >= 25:
                continue
            return

        current = robo.state()
        if current.grasp_point is not None:
            g = list(current.grasp_point)
            high = min(g[2] + 3.5 * u, 0.745 * current.world_scale - 0.04 * u)
        result = travel('grasp descent', g, 1.0, 0.3 * u, precise, 9, yaw)
        if not active():
            return
        if result is not None and not result.reached:
            result = travel('finish descent', g, 1.0, 0.3 * u, precise, 3)
        if not active():
            return
        if result is None or not result.reached:
            if attempt == 0 and robo.state().steps_left >= 25:
                continue
            return

        jaws(True, 4)
        if not active():
            return
        lift = [g[0], g[1], high]
        result = travel('straight lift', lift, -1.0, 0.4 * u, precise, 11)
        if not active():
            return
        acquired = robo.state().holding
        if acquired:
            if result is not None and not result.reached:
                travel('finish clearance', lift, -1.0, 0.4 * u, precise, 3)
            break
        print('lift did not establish holding')
        if attempt == 0 and robo.state().steps_left >= 23:
            jaws(False, 2)
        else:
            return

    if not active() or not robo.state().holding:
        return
    s = robo.state()
    p = s.place_point
    if p is None:
        p = s.desired_goal
    destination = [p[0], p[1], high]
    # Long transfers get the budget they actually need, not nine steps.
    result = travel('carry above target peg', destination, -1.0,
                    0.8 * u, precise, 40, reserve=3)
    if not active():
        return
    if result is not None and not result.reached:
        result = travel('finish placement alignment', destination, -1.0,
                        0.4 * u, precise, 6, reserve=1)
    if not active():
        return
    s = robo.state()
    xy_error = math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1])
    print('pre-release', 'holding', s.holding, 'xy_error', xy_error,
          'steps_left', s.steps_left)
    # Never descend onto the fixture. Release only after lateral alignment.
    if xy_error <= 0.08 * u:
        jaws(False, 6)
        if active():
            jaws(False, min(6, robo.state().steps_left))
    elif active():
        # Use remaining actions for alignment rather than dropping short.
        travel('last alignment', destination, -1.0, 0.4 * u,
               precise, 40, reserve=1)
        if active():
            s = robo.state()
            if math.hypot(s.tip_pos[0] - p[0], s.tip_pos[1] - p[1]) <= 0.08 * u:
                jaws(False, 6)


peg_transfer()
final_state = robo.state()
print('native success', final_state.success, 'steps', final_state.step,
      'steps_left', final_state.steps_left, 'goal_dist', final_state.goal_dist)
