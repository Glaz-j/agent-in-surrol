import math


def active():
    q = robo.state(0)
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def remaining():
    return robo.state(0).steps_left


def yaw_for(q):
    if q.object_yaw is None:
        return q.tip_euler[2]
    a = q.object_yaw
    b = q.tip_euler[2]
    d = (a - b + math.pi / 2) % math.pi - math.pi / 2
    return b + d


def travel(p, jaw, arm, speed, count, angle=None):
    if not active():
        return None
    return robo.move_to(list(p), gripper=jaw, arm=arm,
                        target_yaw=angle, step_clip=speed,
                        max_steps=min(count, remaining()))


def jaws(shut, arm, count):
    if not active():
        return None
    return robo.set_gripper(shut, arm=arm, steps=min(count, remaining()))


def pair(p0, j0, p1, j1, speed, count, a0=None, a1=None):
    if not active():
        return None
    return robo.move_to_both(list(p0), j0, list(p1), j1,
                            target_angle0=a0, target_angle1=a1,
                            step_clip=speed, max_steps=min(count, remaining()))


def report(label):
    q0 = robo.state(0)
    q1 = robo.state(1)
    print(label, 'step', q0.step, 'left', q0.steps_left,
          'holding', q0.holding, q1.holding,
          'distance', q0.goal_dist, 'success', q0.success)


def run_transfer():
    s0 = robo.state(0)
    s1 = robo.state(1)
    if not active() or s0.n_arms != 2:
        return
    if s0.grasp_point is None or s1.grasp_point is None:
        print('Missing grasp geometry; no motion issued')
        return
    scale = s0.world_scale
    u = 0.01 * scale
    ceiling = 0.745 * scale
    middle = -0.5 * u
    g = list(s1.grasp_point)
    receiver_y = max(0.0, min(0.05 * scale,
                             s0.grasp_point[1] + middle - g[1]))
    hover0 = [s0.grasp_point[0], receiver_y, ceiling]
    hover1 = [g[0], g[1], min(g[2] + 2.0 * u, ceiling)]
    r = pair(hover0, 1.0, hover1, 1.0, u, 8,
             yaw_for(s0), yaw_for(s1))
    report('approach')
    if not active():
        return
    if r is None or not r.second.reached:
        r1 = travel(hover1, 1.0, 1, u, 3)
        if r1 is None or not r1.reached:
            print('Source hover not reached')
            return

    acquired = False
    high = min(g[2] + 3.0 * u, ceiling - 0.2 * u)
    for attempt in range(2):
        if not active():
            return
        q = robo.state(1)
        if q.grasp_point is None:
            return
        g = list(q.grasp_point)
        if attempt == 1:
            if remaining() < 28:
                print('Insufficient budget for pickup retry and delivery')
                return
            retry_hover = [g[0], g[1], min(g[2] + 0.8 * u, ceiling)]
            r1 = travel(retry_hover, 1.0, 1, u, 5, yaw_for(q))
            if r1 is None or not r1.reached or not active():
                return
            q = robo.state(1)
            if q.grasp_point is None:
                return
            g = list(q.grasp_point)
        r1 = travel(g, 1.0, 1, 0.5 * u, 6, yaw_for(q))
        if r1 is None or not active():
            return
        if not r1.reached:
            print('Source descent incomplete')
            return
        q = robo.state(1)
        if q.grasp_point is None:
            return
        live_g = list(q.grasp_point)
        error = math.sqrt(sum([(q.tip_pos[k] - live_g[k]) ** 2 for k in range(3)]))
        if error > 0.02 * u:
            r1 = travel(live_g, 1.0, 1, 0.4 * u, 2)
            if r1 is None or not r1.reached or not active():
                return
        g = live_g
        high = min(g[2] + 3.0 * u, ceiling - 0.2 * u)
        jaws(True, 1, 4 if attempt == 0 else 3)
        if not active():
            return
        lift_speed = (0.7 if attempt == 0 else 0.8) * u
        r1 = travel([g[0], g[1], high], -1.0, 1, lift_speed, 6)
        report('pickup lift')
        if not active():
            return
        if robo.state(1).holding:
            if r1 is None or not r1.reached:
                r1 = travel([g[0], g[1], high], -1.0, 1, 0.7 * u, 2)
                if r1 is None or not r1.reached:
                    return
            acquired = True
            break
        print('Pickup not attached; retry only if budget permits')
    if not acquired or not active():
        return

    q0 = robo.state(0)
    q1 = robo.state(1)
    if q0.grasp_point is None:
        return
    carry = [q1.tip_pos[0], middle, high]
    shift_y = middle - q1.tip_pos[1]
    predicted_hover = [q0.grasp_point[0],
                       max(0.0, min(0.05 * scale, q0.grasp_point[1] + shift_y)),
                       ceiling]
    r = pair(predicted_hover, 1.0, carry, -1.0, 0.7 * u, 8,
             yaw_for(q0), None)
    report('midline carry')
    if not active() or not robo.state(1).holding:
        return
    if r is None or not r.second.reached:
        print('Midline carry incomplete')
        return

    q0 = robo.state(0)
    if q0.grasp_point is None:
        return
    hand = list(q0.grasp_point)
    if hand[1] < -0.004 * scale or hand[1] > 0.05 * scale:
        print('Receiving grasp outside measured workspace')
        return
    r0 = travel([hand[0], hand[1], ceiling], 1.0, 0, u, 4, yaw_for(q0))
    if r0 is None or not r0.reached or not active():
        return
    q0 = robo.state(0)
    if q0.grasp_point is None or not robo.state(1).holding:
        return
    hand = list(q0.grasp_point)
    r0 = travel(hand, 1.0, 0, 0.4 * u, 4)
    if r0 is None or not r0.reached or not active():
        return
    jaws(True, 0, 3)
    if not active():
        return
    jaws(False, 1, 2)
    if not active():
        return
    q1 = robo.state(1)
    r1 = travel([q1.tip_pos[0], q1.tip_pos[1], ceiling], 1.0, 1, u, 3)
    report('handoff and upward retreat')
    if not active():
        return
    if r1 is None or not r1.reached:
        print('Donor retreat incomplete')
        return
    q0 = robo.state(0)
    if not q0.holding:
        if q0.jaw_opening > 0.03 and remaining() >= 9:
            travel([q0.tip_pos[0], q0.tip_pos[1],
                    min(ceiling, q0.tip_pos[2] + 0.4 * u)],
                   -1.0, 0, 0.4 * u, 2)
        if not active() or not robo.state(0).holding:
            print('Receiving attachment not verified; delivery cancelled')
            return

    q0 = robo.state(0)
    dest = q0.place_point
    if dest is None:
        dest = q0.desired_goal
    if remaining() <= 1:
        return
    delivery = [dest[0], dest[1], q0.tip_pos[2]]
    r0 = travel(delivery, -1.0, 0, 0.7 * u, min(10, remaining() - 1))
    report('delivery at carry height')
    if not active():
        return
    if r0 is None or not r0.reached or not robo.state(0).holding:
        print('Delivery not verified; no blind release')
        return
    jaws(False, 0, 6)
    report('release and settle')


run_transfer()
report('final native result')