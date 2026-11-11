import math


def active():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def drive(point, grip, speed, tolerance, allowance, yaw=None):
    if not active():
        return None
    q = robo.state()
    result = robo.move_to([float(point[0]), float(point[1]), float(point[2])],
                          gripper=grip, target_yaw=yaw,
                          step_clip=speed, tol=tolerance,
                          max_steps=min(allowance, q.steps_left))
    return result


def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))


def needle_pick_policy():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    for attempt in range(2):
        if not active():
            return
        q = robo.state()
        if not q.holding:
            if attempt > 0 and q.steps_left < 20:
                print('Retry uses remaining budget:', q.steps_left)
            if q.grasp_point is None:
                print('No public grasp point available')
                return
            g = list(q.grasp_point)
            yaw = None
            if q.object_yaw is not None:
                yaw = q.tip_euler[2] + ((q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
            hover = [g[0], g[1], g[2] + 1.0 * u]
            allowance = min(16, int(math.ceil(distance(q.tip_pos, hover) / u)) + 6)
            result = drive(hover, 1.0, u, 0.06 * u, allowance, yaw)
            print('Approach:', result)
            if not active():
                return
            if result is None or not result.reached:
                continue
            q = robo.state()
            if q.grasp_point is None:
                return
            g = list(q.grasp_point)
            baseline_z = q.achieved_goal[2]
            result = drive(g, 1.0, 0.3 * u, fine, 9, yaw)
            print('Precise descent:', result)
            if not active():
                return
            if result is None or not result.reached:
                continue
            grip_result = robo.set_gripper(True, steps=min(4, robo.state().steps_left))
            print('Close:', grip_result)
            if not active():
                return
            lift = [g[0], g[1], g[2] + 1.0 * u]
            result = drive(lift, -1.0, 0.4 * u, fine, 7)
            q = robo.state()
            print('Clearance lift:', result, 'holding:', q.holding)
            if not active():
                return
            if not q.holding and q.achieved_goal[2] > baseline_z + 0.15 * u:
                result = drive([g[0], g[1], g[2] + 1.6 * u], -1.0,
                               0.4 * u, fine, 5)
                q = robo.state()
                print('Additional attachment clearance:', result, q.holding)
            if not active():
                return
            if not robo.state().holding:
                print('Grasp did not attach; replan from live grasp point')
                continue
            clearance_z = g[2] + 0.9 * u
        else:
            clearance_z = q.tip_pos[2]

        for correction in range(3):
            if not active():
                return
            q = robo.state()
            if not q.holding:
                print('Attachment lost; retry from current geometry')
                break
            target = [q.tip_pos[i] + q.desired_goal[i] - q.achieved_goal[i] for i in range(3)]
            # The object is already clear of the tray. An elevated diagonal
            # avoids the parent's unnecessary full lift plus horizontal leg.
            # For a lower goal, retain a high traverse before descending.
            horizontal = math.sqrt((target[0] - q.tip_pos[0]) ** 2 + (target[1] - q.tip_pos[1]) ** 2)
            if target[2] < clearance_z and horizontal > 0.1 * u:
                crossing = [target[0], target[1], max(q.tip_pos[2], clearance_z)]
                result = drive(crossing, -1.0, 0.4 * u, 0.04 * u,
                               robo.state().steps_left)
                print('Clear traverse:', result)
                if not active():
                    return
                q = robo.state()
                if not q.holding:
                    break
                target = [q.tip_pos[i] + q.desired_goal[i] - q.achieved_goal[i] for i in range(3)]
            allowance = min(q.steps_left, int(math.ceil(distance(q.tip_pos, target) / (0.4 * u))) + 5)
            result = drive(target, -1.0, 0.4 * u, fine, allowance)
            print('Goal correction:', result)
            if not active():
                return
            if result is not None and not result.reached:
                print('Residual goal distance:', robo.state().goal_dist)
        if robo.state().holding:
            return
