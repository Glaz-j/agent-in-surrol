import math


def running():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(point, grip, speed, tolerance, allowance, yaw=None):
    if not running():
        return None
    s = robo.state()
    return robo.move_to(list(point), gripper=grip, target_yaw=yaw,
                        step_clip=speed, tol=tolerance,
                        max_steps=min(allowance, s.steps_left))


def jaws(closed, count):
    if running():
        return robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
    return None


def nearest_yaw(s):
    if s.object_yaw is None:
        return None
    a = s.tip_euler[2]
    return a + (s.object_yaw - a + math.pi / 2.0) % math.pi - math.pi / 2.0


def needle_pick():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    clearance = initial.tip_pos[2]
    if initial.grasp_point is not None:
        clearance = initial.grasp_point[2] + 1.2 * u

    for attempt in range(3):
        if not running():
            return
        s = robo.state()
        if not s.holding:
            if s.grasp_point is None:
                return
            if attempt > 0:
                jaws(False, 2)
                if not running():
                    return
                s = robo.state()
            g = list(s.grasp_point)
            clearance = g[2] + 1.2 * u
            angle = nearest_yaw(s)
            hover = [g[0], g[1], g[2] + u]
            print('Approach', attempt + 1, 'remaining', s.steps_left)
            result = travel(hover, 1.0, 0.9 * u, 0.04 * u, 16, angle)
            if not running():
                return
            if not result.reached:
                result = travel(hover, 1.0, 0.8 * u, fine, 6, angle)
                if not running():
                    return
                if not result.reached:
                    continue
            if not result.angle_reached:
                # Try alignment at a different height, not repeatedly at a stalled pose.
                higher = [g[0], g[1], g[2] + 2.0 * u]
                travel(higher, 1.0, 0.8 * u, 0.04 * u, 6, angle)
                if not running():
                    return

            # Reobserve before the final descent in case contact displaced the needle.
            s = robo.state()
            live_g = list(s.grasp_point)
            lateral = math.hypot(live_g[0] - g[0], live_g[1] - g[1])
            if lateral > 0.04 * u:
                travel([live_g[0], live_g[1], live_g[2] + u],
                       1.0, 0.8 * u, fine, 6, nearest_yaw(s))
                if not running():
                    return
            g = list(robo.state().grasp_point)
            clearance = g[2] + 1.2 * u
            angle = nearest_yaw(robo.state())
            result = travel(g, 1.0, 0.3 * u, fine, 12, angle)
            if not running():
                return
            if not result.reached:
                result = travel(list(robo.state().grasp_point), 1.0,
                                0.3 * u, fine, 5, angle)
                if not running():
                    return
                if not result.reached:
                    continue
            print('Close and lift', robo.state().step)
            jaws(True, 4)
            if not running():
                return
            s = robo.state()
            travel([s.tip_pos[0], s.tip_pos[1], clearance],
                   -1.0, 0.4 * u, 0.025 * u, 8)
            if not running():
                return
            s = robo.state()
            print('Verified grasp', s.holding, 'remaining', s.steps_left)
            if not s.holding:
                continue

        # Complete the straight vertical lift before any loaded lateral travel.
        # Use the measured tip-to-tracked-point offset, not a remembered goal height.
        s = robo.state()
        target_z = s.desired_goal[2] + s.tip_pos[2] - s.achieved_goal[2]
        carry_z = max(clearance, target_z)
        result = travel([s.tip_pos[0], s.tip_pos[1], carry_z],
                        -1.0, 0.4 * u, 0.04 * u, 12)
        if not running():
            return
        s = robo.state()
        if not s.holding:
            continue
        if s.tip_pos[2] < clearance - 0.08 * u:
            # Still too low for lateral travel; retry the vertical leg safely.
            travel([s.tip_pos[0], s.tip_pos[1], clearance],
                   -1.0, 0.4 * u, fine, 6)
            if not running():
                return
            s = robo.state()
            if not s.holding or s.tip_pos[2] < clearance - 0.08 * u:
                continue

        target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]
                  for i in range(3)]
        print('Carry', s.step, 'goal distance', s.goal_dist)
        travel([target[0], target[1], max(s.tip_pos[2], target[2])],
               -1.0, 0.6 * u, 0.04 * u, 12)
        if not running():
            return

        # NeedlePick is an elevated-object goal: keep the grasp, do not drop it.
        # Re-estimate the offset after transport to correct slip and servo residuals.
        for correction in range(6):
            if not running():
                return
            s = robo.state()
            if not s.holding:
                break
            target = [s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]
                      for i in range(3)]
            result = travel(target, -1.0, 0.4 * u, fine, 6)
            if not running():
                return
            if result.steps_used == 0:
                jaws(True, 1)


needle_pick()
final_state = robo.state()
print('Native result:', final_state.success, 'steps:', final_state.step,
      'remaining:', final_state.steps_left, 'goal distance:', final_state.goal_dist)
