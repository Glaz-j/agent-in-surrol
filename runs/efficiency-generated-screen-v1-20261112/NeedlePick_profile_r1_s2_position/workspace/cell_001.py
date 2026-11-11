import math

u = 0.01 * robo.state().world_scale

def active():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0

def travel(point, jaw, speed, tolerance, limit, yaw=None):
    q = robo.state()
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    return robo.move_to(list(point), gripper=jaw, target_yaw=yaw,
                        step_clip=speed, tol=tolerance,
                        max_steps=min(limit, q.steps_left))

def grip_command(closed, count):
    q = robo.state()
    if not q.terminated and not q.truncated and q.steps_left > 0:
        result = robo.set_gripper(closed, steps=min(count, q.steps_left))
        print('Jaw', closed, result)

def pick_and_deliver():
    for attempt in range(2):
        if not active():
            return
        q = robo.state()
        if not q.holding:
            if q.grasp_point is None:
                return
            g = list(q.grasp_point)
            yaw = q.object_yaw
            if yaw is not None:
                yaw = q.tip_euler[2] + (yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
            hover = [g[0], g[1], g[2] + 1.0 * u]
            result = travel(hover, 1.0, 1.0 * u, 0.04 * u, 16, yaw)
            print('Approach', attempt, result)
            if not active():
                return
            if result is None:
                return
            if not result.reached or not result.angle_reached:
                # A different, higher pose gives stalled alignment another opportunity.
                hover = [g[0], g[1], g[2] + 2.5 * u]
                result = travel(hover, 1.0, 0.8 * u, 0.04 * u, 10, yaw)
                print('Approach recovery', result)
                if not active():
                    return
                if result is None or not result.reached:
                    continue
            q = robo.state()
            g = list(q.grasp_point)
            result = travel(g, 1.0, 0.3 * u, 0.02 * u, 12, yaw)
            print('Precise descent', result)
            if not active():
                return
            if result is None or not result.reached:
                continue
            q = robo.state()
            if q.object_yaw is not None:
                error = (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
                if abs(error) > 0.15:
                    # Do not close across a misaligned needle.
                    continue
            grip_command(True, 4)
            if not active():
                return
            # Freeze the pre-grasp height. First clear the tray vertically.
            result = travel([g[0], g[1], g[2] + 1.2 * u], -1.0,
                            0.4 * u, 0.02 * u, 6)
            print('Clearance lift', result)
            if not active():
                return
            q = robo.state()
            if not q.holding:
                # Preserve the proven full lift if attachment is delayed.
                result = travel([g[0], g[1], g[2] + 3.5 * u], -1.0,
                                0.4 * u, 0.02 * u, 10)
                print('Full lift recovery', result)
                if not active():
                    return
                q = robo.state()
            if not q.holding:
                print('No attachment; retry from current grasp geometry')
                continue
        # The needle is now clear and rigidly attached. There is no fixture
        # requiring a tall horizontal traverse or a release in NeedlePick.
        for correction in range(6):
            if not active():
                return
            q = robo.state()
            if not q.holding:
                break
            target = [q.tip_pos[i] + q.desired_goal[i] - q.achieved_goal[i]
                      for i in range(3)]
            result = travel(target, -1.0, 0.4 * u, 0.02 * u, 4)
            print('Attached transport', correction, result)
            if not active():
                return
        if robo.state().holding:
            # Continue goal correction rather than dropping a successfully
            # acquired needle or declaring success from tool position.
            while active() and robo.state().holding:
                q = robo.state()
                target = [q.tip_pos[i] + q.desired_goal[i] - q.achieved_goal[i]
                          for i in range(3)]
                result = travel(target, -1.0, 0.4 * u, 0.01 * u, 4)
                print('Final correction', result)
                if result is None:
                    return
                if result.steps_used == 0 and active():
                    grip_command(True, 1)
            if not active():
                return

pick_and_deliver()