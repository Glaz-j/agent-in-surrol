import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def transfer_block():
    s = robo.state()
    if not active() or s.grasp_point is None:
        return
    u = 0.01 * s.world_scale
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    yaw = s.object_yaw
    if yaw is not None:
        yaw = yaw + math.pi

    print('Approach: align above the observed grasp point')
    hover = robo.move_to(
        [g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
        target_yaw=yaw, step_clip=0.8 * u,
        max_steps=min(13, robo.state().steps_left))
    print(hover)
    if not active():
        return
    if not hover.reached:
        print('Hover not reached; do not descend or close blindly')
        return

    descent = robo.move_to(
        g, gripper=1.0, target_yaw=yaw, step_clip=0.3 * u,
        max_steps=min(10, robo.state().steps_left))
    print('Grasp descent', descent)
    if not active():
        return
    if not descent.reached:
        print('Grasp point not reached; do not close')
        return
    if robo.state().steps_left < 5:
        return

    print('Close', robo.set_gripper(True, steps=4))
    if not active():
        return
    lift = robo.move_to(
        [g[0], g[1], high], gripper=-1.0,
        step_clip=0.4 * u, max_steps=min(10, robo.state().steps_left))
    print('Vertical lift', lift)
    if not active():
        return
    s = robo.state()
    print('Lift verification', s.holding, s.steps_left)
    if not lift.reached or not s.holding:
        print('Verified lift and holding are required before transport')
        return

    p = s.place_point
    if p is None:
        p = s.desired_goal
    target = [p[0], p[1], high]
    travel_budget = s.steps_left - 2
    if travel_budget < 1:
        return
    print('Transport: remaining-budget allocation', travel_budget, target)
    transport = robo.move_to(
        target, gripper=-1.0, step_clip=0.8 * u,
        max_steps=travel_budget)
    print(transport)
    if not active():
        return
    s = robo.state()
    if not transport.reached:
        print('Transport incomplete; retain closed jaws instead of releasing short')
        return
    if not s.holding:
        print('Holding lost during transport; placement is unconfirmed')
        return

    print('Release above fixture', robo.set_gripper(
        False, steps=min(6, s.steps_left)))
    s = robo.state()
    if active() and not s.holding:
        print('Allow remaining settling time', robo.set_gripper(
            False, steps=min(6, s.steps_left)))


transfer_block()
result = robo.state()
print('Native outcome', result.success, 'distance', result.goal_dist,
      'steps', result.step, 'remaining', result.steps_left)
