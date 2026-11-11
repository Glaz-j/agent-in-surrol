def remaining_transfer():
    a = robo.state(0)
    b = robo.state(1)
    print('Recovery state', a, b)
    unit = 0.01 * a.world_scale
    ceiling = max(a.tip_pos[2], b.tip_pos[2])

    def live():
        s = robo.state(0)
        return not s.terminated and (not s.truncated) and (s.steps_left > 0)

    def go(p, grip, arm, speed, count, angle=None, tolerance=None):
        if not live():
            return None
        result = robo.move_to(list(p), gripper=grip, arm=arm, target_yaw=angle, step_clip=speed, tol=tolerance, max_steps=min(count, robo.state(0).steps_left))
        print('Motion', arm, result)
        return result

    def jaws(closed, arm, count):
        if live():
            print('Grip', arm, robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(0).steps_left)))
    if not live():
        return
    if not a.holding and (not b.holding):
        hover = np.array(b.tip_pos)
        hover[2] += 0.5 * unit
        angle = b.object_yaw
        angle += round((b.tip_euler[2] - angle) / math.pi) * math.pi
        go(hover, 1, 1, unit, 2, angle)
        if not live():
            return
        b = robo.state(1)
        grip_point = np.array(b.grasp_point)
        result = go(grip_point, 1, 1, 0.5 * unit, 3)
        if not live():
            return
        b = robo.state(1)
        if np.linalg.norm(np.array(b.tip_pos) - grip_point) > 0.08 * unit:
            go(grip_point, -1, 1, 0.3 * unit, 2)
        jaws(True, 1, 2)
        if not live():
            return
        b = robo.state(1)
        raised = np.array(b.tip_pos)
        raised[2] = min(ceiling - 0.6 * unit, max(grip_point[2] + 3.0 * unit, b.desired_goal[2] + 2.5 * unit))
        go(raised, -1, 1, unit, 4)
        if not live():
            return
        b = robo.state(1)
        print('Source lift verification', b)
        if not b.holding:
            print('Grasp not verified; no unsupported success claim')
            return
    a = robo.state(0)
    b = robo.state(1)
    if not a.holding and b.holding:
        carry = np.array(b.tip_pos)
        carry[1] += 0.3 * unit - a.grasp_point[1]
        carry[1] = min(-0.1 * unit, carry[1])
        go(carry, -1, 1, 0.7 * unit, 5, tolerance=0.04 * unit)
        if not live() or not robo.state(1).holding:
            return
        a = robo.state(0)
        hover = np.array(a.grasp_point)
        hover[2] = ceiling
        angle = a.object_yaw
        angle += round((a.tip_euler[2] - angle) / math.pi) * math.pi
        go(hover, 1, 0, unit, 2, angle, 0.04 * unit)
        if not live():
            return
        grasp = np.array(robo.state(0).grasp_point)
        result = go(grasp, 1, 0, 0.5 * unit, 3)
        if not live():
            return
        if np.linalg.norm(np.array(robo.state(0).tip_pos) - grasp) > 0.08 * unit:
            print('Receiver too far from grasp point; preserving source grip')
            return
        jaws(True, 0, 3)
        jaws(False, 1, 1)
        if not live():
            return
        b = robo.state(1)
        retreat = np.array(b.tip_pos)
        retreat[2] = ceiling
        go(retreat, 1, 1, unit, 2, tolerance=0.04 * unit)
        if not live():
            return
        a = robo.state(0)
        print('Receiver verification', a)
        if not a.holding:
            jaws(True, 0, 1)
            a = robo.state(0)
        if not a.holding:
            print('Handoff not verified')
            return
    if not live():
        return
    a = robo.state(0)
    if a.holding:
        target = np.array(a.place_point)
        target[:2] = np.array(a.desired_goal)[:2] + np.array(a.tip_pos)[:2] - np.array(a.object_pos)[:2]
        target[2] = a.tip_pos[2]
        available = a.steps_left
        if available > 4:
            go(target, -1, 0, 0.8 * unit, available - 4, tolerance=0.04 * unit)
        if not live():
            return
        a = robo.state(0)
        error = np.array(a.desired_goal)[:2] - np.array(a.object_pos)[:2]
        if np.linalg.norm(error) > 0.12 * unit and a.steps_left > 5:
            corrected = np.array(a.tip_pos)
            corrected[:2] += error
            go(corrected, -1, 0, 0.7 * unit, min(2, a.steps_left - 4))
        if live():
            jaws(False, 0, min(8, robo.state(0).steps_left))
        if live():
            jaws(False, 0, min(8, robo.state(0).steps_left))