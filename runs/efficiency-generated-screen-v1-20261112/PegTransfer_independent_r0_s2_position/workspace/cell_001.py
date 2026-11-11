import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(target, grip, speed, tolerance, angle=None, reserve=0, limit=20):
    if not active():
        return False
    allowance = min(limit, robo.state().steps_left - reserve)
    if allowance <= 0:
        return False
    result = robo.move_to(list(target), gripper=grip, target_yaw=angle,
                          step_clip=speed, tol=tolerance, max_steps=allowance)
    print('move', result.steps_used, result.reached, result.final_dist)
    return result.reached


def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaws', closed, result.steps_used, result.grasp_constraint)


def transfer():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    precise = 0.02 * u
    high = None
    acquired = initial.holding
    if acquired:
        high = initial.tip_pos[2]

    for attempt in range(2):
        if acquired or not active():
            break
        if attempt > 0:
            if robo.state().steps_left < 14:
                break
            jaws(False, 2)
        s = robo.state()
        if s.grasp_point is None or not active():
            return
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        yaw = None
        if s.object_yaw is not None:
            current = s.tip_euler[2]
            yaw = current + (s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2
        hover = [g[0], g[1], g[2] + 1.5 * u]
        print('approach', attempt, 'remaining', s.steps_left)
        arrived = travel(hover, 1, u, 0.06 * u, yaw, reserve=12)
        if not active():
            return
        if not arrived:
            continue
        # Refresh the contact location in case the object moved during approach.
        s = robo.state()
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        arrived = travel(g, 1, 0.4 * u, precise, yaw, reserve=10, limit=10)
        if not active():
            return
        if not arrived:
            error = math.dist(robo.state().tip_pos, g)
            if error < 0.2 * u:
                arrived = travel(g, 1, 0.3 * u, precise, reserve=10, limit=3)
            if not arrived:
                continue
        jaws(True, 4)
        # Freeze the pre-grasp height: a live grasp point rises with the block.
        lifted = travel([g[0], g[1], high], -1, 0.4 * u,
                        0.04 * u, reserve=7, limit=12)
        if not active():
            return
        acquired = robo.state().holding
        print('lift', lifted, 'holding', acquired)
        if acquired and not lifted:
            lifted = travel([g[0], g[1], high], -1, 0.4 * u,
                            0.04 * u, reserve=7, limit=4)
            if not lifted and active():
                return

    if not active() or not acquired:
        return
    s = robo.state()
    p = s.place_point
    if p is None:
        p = s.desired_goal
    destination = [p[0], p[1], high]
    arrived = travel(destination, -1, 0.7 * u, 0.04 * u, reserve=6)
    if not active():
        return
    if not arrived:
        # Spend available slack on actual positioning, not a premature drop.
        arrived = travel(destination, -1, 0.4 * u, 0.04 * u,
                         reserve=3, limit=6)
    if not active():
        return
    if not arrived or not robo.state().holding:
        print('delivery incomplete', robo.state())
        return
    # PegTransfer requires a high release, never a descent onto the target peg.
    jaws(False, 6)
    if active():
        jaws(False, 6)


transfer()
s = robo.state()
print('native result', s.success, 'steps', s.step, 'remaining', s.steps_left,
      'goal distance', s.goal_dist)
