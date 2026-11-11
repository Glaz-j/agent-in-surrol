import math

initial = robo.state()
u = 0.01 * initial.world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))

def drive(point, jaw, speed, tolerance, limit, angle=None):
    s = robo.state()
    if s.success or s.terminated or s.truncated or s.steps_left <= 0:
        return None
    return robo.move_to(list(point), gripper=jaw, target_yaw=angle,
                        step_clip=speed, tol=tolerance,
                        max_steps=min(limit, s.steps_left))

def grip(steps):
    s = robo.state()
    if active():
        return robo.set_gripper(True, steps=min(steps, s.steps_left))
    return None

def grasp_once():
    s = robo.state()
    if s.holding or not active():
        return s.holding
    if s.grasp_point is None:
        return False
    g = list(s.grasp_point)
    angle = None
    if s.object_yaw is not None:
        delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
        angle = s.tip_euler[2] + delta
    hover = [g[0], g[1], g[2] + 1.2 * u]
    arrival = drive(hover, 1.0, 1.0 * u, 0.06 * u, 14, angle)
    print('Approach:', arrival)
    if not active():
        return robo.state().holding
    if arrival is not None and not arrival.reached:
        arrival = drive(hover, 1.0, 0.8 * u, 0.06 * u, 4)
        if not active():
            return robo.state().holding
        if arrival is None or not arrival.reached:
            return False
    fresh = robo.state()
    if fresh.grasp_point is None:
        return False
    current_g = list(fresh.grasp_point)
    lateral_change = math.hypot(current_g[0] - g[0], current_g[1] - g[1])
    g = current_g
    if lateral_change > 0.06 * u:
        arrival = drive([g[0], g[1], g[2] + 1.2 * u], 1.0,
                        0.8 * u, 0.04 * u, 5, angle)
        if not active():
            return robo.state().holding
        if arrival is None or not arrival.reached:
            return False
    descent = drive(g, 1.0, 0.3 * u, 0.02 * u, 9, angle)
    print('Grasp descent:', descent)
    if not active():
        return robo.state().holding
    if descent is None or not descent.reached:
        descent = drive(g, 1.0, 0.3 * u, 0.02 * u, 3)
        if not active():
            return robo.state().holding
        if descent is None or not descent.reached:
            return False
    print('Close:', grip(4))
    if not active():
        return robo.state().holding
    tip = robo.state().tip_pos
    lift = [tip[0], tip[1], g[2] + 1.2 * u]
    print('Vertical clearance:', drive(lift, -1.0, 0.4 * u, 0.04 * u, 7))
    s = robo.state()
    if active() and not s.holding:
        # A short additional vertical lift distinguishes delayed activation
        # from an empty grasp without translating an unsecured needle.
        lift = [s.tip_pos[0], s.tip_pos[1], g[2] + 1.8 * u]
        print('Verify lift:', drive(lift, -1.0, 0.4 * u, 0.04 * u, 4))
    s = robo.state()
    print('Holding:', s.holding, 'steps left:', s.steps_left)
    return s.holding

def deliver():
    for correction in range(4):
        s = robo.state()
        if not active() or not s.holding:
            return
        # Correct the tracked point, including the measured tip/object offset.
        target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]
                  for i in range(3)]
        allowance = max(4, int(math.ceil(distance(target, s.tip_pos) / (0.4 * u))) + 4)
        result = drive(target, -1.0, 0.4 * u, 0.02 * u, min(allowance, 20))
        print('Goal correction:', result)
        if not active() or not robo.state().holding:
            return
        if result is not None and result.reached:
            # Allow one physical settling step if position convergence preceded
            # the native success callback. Keep the needle securely closed.
            grip(1)
        elif correction == 0:
            # Only on a failed direct carry, separate the remaining vertical
            # and horizontal motion rather than repeating a blocked diagonal.
            s = robo.state()
            corrected_z = s.tip_pos[2] + s.desired_goal[2] - s.achieved_goal[2]
            if corrected_z > s.tip_pos[2] + 0.06 * u:
                drive([s.tip_pos[0], s.tip_pos[1], corrected_z],
                      -1.0, 0.4 * u, 0.04 * u, 6)
