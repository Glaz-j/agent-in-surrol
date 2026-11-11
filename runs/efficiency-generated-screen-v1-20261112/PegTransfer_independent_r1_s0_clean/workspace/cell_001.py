import math

s0 = robo.state()
u = 0.01 * s0.world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def travel(target, grip, speed, tolerance, yaw=None, reserve=0):
    s = robo.state()
    if not active() or s.steps_left <= reserve:
        return None
    distance = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    estimate = int(math.ceil(distance / speed)) + 5
    if yaw is not None:
        error = abs((yaw - s.tip_euler[2] + math.pi) % (2 * math.pi) - math.pi)
        estimate = max(estimate, int(math.ceil(error / 0.52)) + 4)
    result = robo.move_to(list(target), gripper=grip, target_yaw=yaw,
                          step_clip=speed, tol=tolerance,
                          max_steps=min(estimate, s.steps_left - reserve))
    print('move', grip, result.reached, result.steps_used, robo.state().steps_left)
    return result

def grip_command(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaw', closed, result.steps_used, robo.state().holding)

def transfer_block():
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if attempt > 0 and s.steps_left < 18:
            return
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        # Freeze the resting grasp height before lifting; it must not be
        # recomputed from the grasp point of an already elevated block.
        high = g[2] + 3.5 * u
        yaw = None
        if s.object_yaw is not None:
            yaw = s.tip_euler[2] + ((s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
        print('approach', attempt, 'remaining', s.steps_left)
        # A shorter vertical final leg removes the original hover overshoot.
        hover = [g[0], g[1], g[2] + 1.2 * u]
        r = travel(hover, 1.0, 1.0 * u, 0.05 * u, yaw, reserve=12)
        if not active():
            return
        if r is None or not r.reached:
            continue
        # Refresh the grasp target in case contact or settling moved the block.
        s = robo.state()
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        r = travel(g, 1.0, 0.3 * u, 0.02 * u, yaw, reserve=12)
        if not active():
            return
        if r is None or not r.reached:
            continue
        grip_command(True, 4)
        if not active():
            return
        # Keep the original conservative loaded lift and full peg clearance.
        r = travel([g[0], g[1], high], -1.0, 0.4 * u, 0.04 * u, reserve=6)
        if not active():
            return
        s = robo.state()
        print('lift', s.holding, 'remaining', s.steps_left)
        if not s.holding:
            # The next approach reopens the jaws and uses the current block.
            continue
        if r is None or not r.reached:
            r = travel([s.tip_pos[0], s.tip_pos[1], high], -1.0,
                       0.4 * u, 0.04 * u, reserve=6)
            if not active():
                return
            if r is None or not r.reached:
                return
        arrived = False
        for correction in range(2):
            if not active():
                return
            s = robo.state()
            if not s.holding:
                break
            p = s.place_point if s.place_point is not None else s.desired_goal
            # The fixture adapter already includes the block-to-peg offset.
            r = travel([p[0], p[1], high], -1.0, 0.8 * u,
                       0.03 * u, reserve=6)
            if not active():
                return
            if r is not None and r.reached:
                arrived = True
                break
        if not arrived:
            if not robo.state().holding:
                continue
            return
        if not robo.state().holding:
            continue
        # Do not descend onto the target peg: release from clearance height.
        print('release', robo.state().steps_left)
        grip_command(False, 6)
        if not active():
            return
        # Allow additional settling only when the native predicate needs it.
        grip_command(False, 4)
        if not active():
            return

transfer_block()
s_end = robo.state()
print('native_success', s_end.success, 'steps', s_end.step,
      'remaining', s_end.steps_left, 'goal_distance', s_end.goal_dist)
