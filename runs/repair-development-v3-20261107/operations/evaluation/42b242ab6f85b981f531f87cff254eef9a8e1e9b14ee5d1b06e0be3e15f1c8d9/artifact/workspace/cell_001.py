import math


def active():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0


def travel(point, grip, speed, allowance, angle=None):
    q = robo.state()
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    count = min(int(allowance), q.steps_left)
    if count <= 0:
        return None
    result = robo.move_to(list(point), gripper=grip, target_yaw=angle,
                          step_clip=speed, max_steps=count)
    print('motion', result.reached, result.angle_reached,
          result.final_dist, result.steps_used, robo.state().steps_left)
    return result


def jaws(closed, duration):
    q = robo.state()
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    result = robo.set_gripper(closed, steps=min(duration, q.steps_left))
    print('jaws', closed, result.jaw_opening_final, result.grasp_constraint)
    return result


def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))


def equivalent_yaw(q):
    if q.object_yaw is None:
        return None
    delta = (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return q.tip_euler[2] + delta


def transfer_block():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    if initial.grasp_point is None or not active():
        return
    high = initial.grasp_point[2] + 3.5 * u
    secured = False
    for attempt in range(2):
        if not active():
            return
        q = robo.state()
        if attempt > 0:
            if q.steps_left < 20:
                print('Insufficient budget for a second pickup')
                return
            jaws(False, 1)
            if not active():
                return
            q = robo.state()
        if q.grasp_point is None:
            return
        g = list(q.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * q.world_scale)
        yaw = equivalent_yaw(q)
        hover = [g[0], g[1], g[2] + 2.0 * u]
        print('pickup', attempt + 1, 'remaining', q.steps_left)
        result = travel(hover, 1.0, u, 14, yaw)
        if not active():
            return
        if result is None or not result.reached:
            print('Hover not reached; no blind descent')
            continue
        # Refresh the resting grasp geometry; never use a post-lift z to set height.
        q = robo.state()
        g = list(q.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * q.world_scale)
        # Rotate above the block, not while the open fingers contact it.
        result = travel([g[0], g[1], g[2] + 0.5 * u], 1.0, 0.5 * u, 5)
        if not active():
            return
        if result is None or not result.reached:
            print('Pregrasp approach blocked')
            continue
        g = list(robo.state().grasp_point)
        result = travel(g, 1.0, 0.3 * u, 4)
        if not active():
            return
        if result is None or not result.reached:
            # A short live-target correction is cheaper than closing off target.
            g = list(robo.state().grasp_point)
            result = travel(g, 1.0, 0.3 * u, 2)
            if not active():
                return
        if result is None or not result.reached:
            print('Exact grasp target not reached; retry from above')
            continue
        high = min(g[2] + 3.5 * u, 0.745 * initial.world_scale)
        jaws(True, 4)
        if not active():
            return
        # Closure alone is not evidence of a grasp. Lift with closed jaws.
        result = travel([g[0], g[1], high], -1.0, 0.4 * u, 10)
        if not active():
            return
        q = robo.state()
        print('lift verification', q.holding, q.goal_dist, q.steps_left)
        if q.holding:
            if result is None or not result.reached:
                print('Holding, but transport clearance not reached')
                return
            secured = True
            break
        print('No verified hold; do not transport an empty tool')
    if not secured or not active():
        return
    q = robo.state()
    p = q.place_point
    if p is None:
        p = q.desired_goal
    target = [p[0], p[1], high]
    # Allow the actual measured route length, not the parent's fixed nine steps.
    predicted = int(math.ceil(distance(q.tip_pos, target) / (0.8 * u))) + 2
    allowance = min(predicted, q.steps_left - 1)
    print('delivery budget', predicted, allowance, q.steps_left)
    result = travel(target, -1.0, 0.8 * u, allowance)
    if not active():
        return
    if result is None or not result.reached:
        print('Delivery incomplete; retaining the block rather than releasing short')
        return
    q = robo.state()
    if not q.holding:
        print('Hold lost during delivery; no claim of placement')
        return
    # Account for any observed rotation of the block in the jaws.
    p = q.place_point
    if p is not None:
        revised = [p[0], p[1], high]
        if distance(q.tip_pos, revised) > 0.03 * u:
            if q.steps_left <= 1:
                print('No budget for placement correction')
                return
            result = travel(revised, -1.0, 0.4 * u, min(3, q.steps_left - 1))
            if not active():
                return
            if result is None or not result.reached or not robo.state().holding:
                print('Placement correction unverified; retaining grip')
                return
    # PegTransfer needs a high release, not descent onto the fixture.
    jaws(False, 6)
    if active():
        q = robo.state()
        if not q.holding:
            jaws(False, min(3, q.steps_left))


transfer_block()
last = robo.state()
print('Native outcome:', 'success' if last.success else 'not successful',
      'steps', last.step, 'remaining', last.steps_left,
      'goal distance', last.goal_dist, 'holding', last.holding)
