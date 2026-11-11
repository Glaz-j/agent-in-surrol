import math


def running():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def separation(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))


def servo(point, jaw, speed, tolerance, yaw=None):
    # Native feedback handles transient gain changes. Retry only while
    # measured translation is progressing, never merely because time elapsed.
    result = None
    for leg in range(3):
        if not running():
            break
        before = robo.state()
        old_error = separation(before.tip_pos, point)
        result = robo.move_to(list(point), gripper=jaw,
                              target_yaw=yaw, step_clip=speed,
                              tol=tolerance,
                              max_steps=min(12, before.steps_left))
        if not running() or result.reached:
            break
        after = robo.state()
        new_error = separation(after.tip_pos, point)
        if old_error - new_error < 0.002 * after.world_scale:
            break
    return result


def yaw_error(q):
    if q.object_yaw is None:
        return 0.0
    # A half turn gives the same two-jaw grasp.
    return abs((q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)


def pick_and_deliver():
    initial = robo.state()
    unit = 0.01 * initial.world_scale
    precise = 0.02 * unit
    for attempt in range(2):
        if not running():
            return
        q = robo.state()
        if not q.holding:
            if attempt > 0:
                if q.steps_left < 16:
                    print('Recovery using remaining budget:', q.steps_left)
                robo.set_gripper(False, steps=min(2, q.steps_left))
                if not running():
                    return
            q = robo.state()
            if q.grasp_point is None:
                return
            grip_site = list(q.grasp_point)
            hover = [grip_site[0], grip_site[1], grip_site[2] + 1.2 * unit]
            approach = servo(hover, 1.0, 0.8 * unit, precise, q.object_yaw)
            if not running():
                return
            q = robo.state()
            # Recover alignment at the proven higher clearance if the
            # compact hover happens to lie in an orientation-limited pose.
            if approach is None or not approach.reached or yaw_error(q) > 0.08:
                grip_site = list(q.grasp_point)
                hover = [grip_site[0], grip_site[1], grip_site[2] + 2.5 * unit]
                approach = servo(hover, 1.0, 0.8 * unit, precise, q.object_yaw)
                if not running():
                    return
                if approach is None or not approach.reached:
                    continue
            q = robo.state()
            grip_site = list(q.grasp_point)
            descent = servo(grip_site, 1.0, 0.3 * unit, precise, q.object_yaw)
            if not running():
                return
            q = robo.state()
            if descent is None or not descent.reached or yaw_error(q) > 0.12:
                continue
            print('Close at observed grasp point:', q.step)
            robo.set_gripper(True, steps=min(4, q.steps_left))
            if not running():
                return
            # Freeze the pre-grasp height: the live grasp link rises with
            # the needle and must not be used as a new tray height.
            lift_target = [grip_site[0], grip_site[1], grip_site[2] + 1.2 * unit]
            servo(lift_target, -1.0, 0.4 * unit, precise)
            if not running():
                return
            q = robo.state()
            if not q.holding:
                # A delayed attachment is different from a missed grasp.
                lift_target[2] = grip_site[2] + 2.0 * unit
                servo(lift_target, -1.0, 0.4 * unit, precise)
                if not running():
                    return
                q = robo.state()
            print('Lift verified:', q.holding, 'step:', q.step)
            if not q.holding:
                continue

        # Only after vertical clearance and verified attachment may the
        # needle travel diagonally. Keep the conservative carrying speed.
        # Recompute the tip-to-tracked-link offset after each short batch.
        for correction in range(50):
            if not running():
                return
            q = robo.state()
            if not q.holding:
                break
            destination = [q.tip_pos[i] + q.desired_goal[i] - q.achieved_goal[i]
                           for i in range(3)]
            result = robo.move_to(destination, gripper=-1.0,
                                  step_clip=0.4 * unit, tol=precise,
                                  max_steps=min(4, q.steps_left))
            if not running():
                return
            now = robo.state()
            if now.step == q.step:
                # Permit the native predicate/physics to update even if
                # the Cartesian servo needed no movement.
                robo.set_gripper(True, steps=1)
        if not running():
            return


pick_and_deliver()
report = robo.state()
print('Native result:', report.success, 'steps:', report.step,
      'steps left:', report.steps_left, 'goal distance:', report.goal_dist)
