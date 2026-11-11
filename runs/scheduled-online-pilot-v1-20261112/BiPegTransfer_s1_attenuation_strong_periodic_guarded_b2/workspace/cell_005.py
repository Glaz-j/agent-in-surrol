def complete_transfer():
    import numpy as np
    import math
    a = robo.state(0)
    b = robo.state(1)
    print('Checkpoint states:', a, b)
    unit = 0.01 * a.world_scale

    def active():
        s = robo.state()
        return not (s.terminated or s.truncated)

    def move(point, grip, arm, steps, speed, **kw):
        if not active():
            return None
        n = min(steps, robo.state().steps_left)
        r = robo.move_to(list(point), grip, arm=arm, max_steps=n, step_clip=speed, **kw)
        print('Move', arm, r)
        return r

    def jaw(close, arm, steps):
        if active():
            r = robo.set_gripper(close, arm=arm, steps=min(steps, robo.state().steps_left))
            print('Jaw', arm, r)
    if not active():
        return
    g = np.array(b.grasp_point, dtype=float)
    high = min(g[2] + 3.0 * unit, 3.725)
    r = move(g, -1, 1, 5, 0.4 * unit)
    if not active():
        return
    if r is None or not r.reached:
        print('Grasp approach still blocked; not assuming contact.', robo.state(1))
        return
    jaw(True, 1, 2)
    move([g[0], g[1], high], -1, 1, 6, 0.7 * unit)
    if not active():
        return
    b = robo.state(1)
    print('After lift:', b)
    if not b.holding:
        print('Lift did not establish a grasp; stopping rather than transporting an empty tool.')
        return
    a = robo.state(0)
    receive_y = 0.018
    shift = receive_y - a.grasp_point[1]
    carry = np.array(b.tip_pos)
    carry[1] = min(-0.005, carry[1] + shift)
    move(carry, -1, 1, 3, 0.7 * unit)
    if not active():
        return
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = 3.725
    angle = a.object_yaw
    angle += round((a.tip_euler[2] - angle) / math.pi) * math.pi
    r = move(hover, 1, 0, 3, unit, target_yaw=angle)
    if not active():
        return
    if r is None or not r.reached:
        print('Receiver hover not reached; keeping donor grip.')
        return
    handoff = np.array(robo.state(0).grasp_point)
    r = move(handoff, 1, 0, 4, 0.4 * unit)
    if not active():
        return
    if r is None or not r.reached:
        print('Receiver descent incomplete; keeping donor grip.')
        return
    jaw(True, 0, 3)
    jaw(False, 1, 2)
    if not active():
        return
    b = robo.state(1)
    move([b.tip_pos[0], b.tip_pos[1], 3.725], 1, 1, 2, unit)
    if not active():
        return
    a = robo.state(0)
    print('Handoff state:', a)
    if not a.holding:
        p = np.array(a.tip_pos)
        p[2] = min(3.715, p[2] + 0.4 * unit)
        move(p, -1, 0, 2, 0.4 * unit)
        a = robo.state(0)
    if not active() or not a.holding:
        print('No confirmed receiver grip:', a)
        return
    dest = a.place_point or a.desired_goal
    budget = max(1, a.steps_left - 6)
    r = move([dest[0], dest[1], a.tip_pos[2]], -1, 0, min(10, budget), 0.7 * unit)
    if not active():
        return
    if r is not None and r.reached:
        jaw(False, 0, 6)
    else:
        print('Placement traverse incomplete; not releasing away from target.')
    print('Final authoritative state:', robo.state(0))