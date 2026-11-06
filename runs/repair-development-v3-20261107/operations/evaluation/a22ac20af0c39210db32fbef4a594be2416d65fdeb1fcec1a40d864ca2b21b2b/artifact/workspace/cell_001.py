import math


def transfer_block():
    s = robo.state()
    if s.success or s.truncated or s.steps_left <= 0:
        return
    if s.grasp_point is None or s.place_point is None:
        print('Required grasp or placement geometry unavailable')
        return

    u = 0.01 * s.world_scale
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    yaw = s.object_yaw
    if yaw is not None:
        yaw = yaw + math.pi
    p = list(s.place_point)
    travel_estimate = int(math.ceil(math.sqrt((p[0] - g[0]) ** 2 + (p[1] - g[1]) ** 2) / (0.8 * u))) + 1
    print('Plan: hover, descend, bounded correction if necessary, close, lift, transport, elevated release; transport estimate', travel_estimate)

    hover = robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=yaw, step_clip=0.8 * u,
                         max_steps=min(13, s.steps_left))
    print('Hover', hover)
    s = robo.state()
    if s.success or s.truncated or not hover.reached:
        return

    descent = robo.move_to(g, gripper=1.0, target_yaw=yaw,
                           step_clip=0.3 * u, max_steps=min(10, s.steps_left))
    print('Descent', descent)
    s = robo.state()
    if s.success or s.truncated:
        return

    if not descent.reached:
        if descent.final_dist > 0.25 * u or s.steps_left <= 20 or s.grasp_point is None:
            print('Approach incomplete; insufficient proximity or recovery budget')
            return
        current_g = list(s.grasp_point)
        correction_distance = math.sqrt(sum([(current_g[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
        if correction_distance > 0.25 * u:
            print('Live grasp point outside bounded correction range')
            return
        g = current_g
        high = g[2] + 3.5 * u
        descent = robo.move_to(g, gripper=1.0, step_clip=0.3 * u,
                               max_steps=min(4, s.steps_left))
        print('Position-only approach correction', descent)
        s = robo.state()
        if s.success or s.truncated or not descent.reached:
            return

    if s.steps_left < 5:
        return
    grip = robo.set_gripper(True, steps=4)
    print('Close', grip)
    s = robo.state()
    if s.success or s.truncated:
        return

    lift = robo.move_to([g[0], g[1], high], gripper=-1.0,
                        step_clip=0.4 * u, max_steps=min(10, s.steps_left))
    print('Lift', lift)
    s = robo.state()
    if s.success or s.truncated:
        return
    print('Post-lift holding', s.holding, 'remaining', s.steps_left)
    if not lift.reached or not s.holding:
        print('Acquisition or clearance not confirmed; withholding transport')
        return
    if s.place_point is None or s.steps_left <= 2:
        return

    p = list(s.place_point)
    destination = [p[0], p[1], high]
    distance = math.sqrt(sum([(destination[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    transport_cap = min(s.steps_left - 2, int(math.ceil(distance / (0.8 * u))) + 3)
    transport = robo.move_to(destination, gripper=-1.0, step_clip=0.8 * u,
                             max_steps=max(1, transport_cap))
    print('Transport', transport)
    s = robo.state()
    if s.success or s.truncated:
        return

    if not transport.reached and s.holding and s.steps_left > 2:
        before = transport.final_dist
        transport = robo.move_to(destination, gripper=-1.0, step_clip=0.8 * u,
                                 max_steps=s.steps_left - 2)
        print('Transport completion', transport, 'previous residual', before)
        s = robo.state()
        if s.success or s.truncated:
            return

    if not transport.reached or not s.holding:
        print('Delivery not confirmed; withholding release', s.goal_dist)
        return

    release = robo.set_gripper(False, steps=min(6, s.steps_left))
    print('Elevated release', release)
    s = robo.state()
    print('Native outcome', s.success, 'goal distance', s.goal_dist, 'remaining', s.steps_left)


transfer_block()
