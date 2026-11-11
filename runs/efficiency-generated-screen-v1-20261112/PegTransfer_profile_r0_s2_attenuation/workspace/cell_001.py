import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def motion(target, grip, speed, tolerance, cap, reserve=0, angle=None):
    s = robo.state()
    available = min(cap, s.steps_left - reserve)
    if not active() or available <= 0:
        return None
    result = robo.move_to(list(target), gripper=grip,
                          target_yaw=angle, step_clip=speed,
                          tol=tolerance, max_steps=available)
    print('motion', result.steps_used, result.reached, robo.state().steps_left)
    return result


def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaws', closed, result.steps_used, robo.state().holding)


def transfer():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    acquired = False
    high = None

    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if s.grasp_point is None:
            print('No public grasp point available')
            return
        if attempt > 0 and s.steps_left < 20:
            print('Insufficient budget for another complete grasp and delivery')
            return

        # Freeze the resting grasp height before closing or lifting.
        g = list(s.grasp_point)
        high = min(g[2] + 3.5 * u, 0.744 * s.world_scale)
        yaw = None
        if s.object_yaw is not None:
            current = s.tip_euler[2]
            yaw = current + ((s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2)

        # A shorter vertical approach removes unnecessary down-and-up travel.
        # Rotate during the fast, empty-handed traversal, not at contact.
        hover = [g[0], g[1], g[2] + 1.5 * u]
        print('approach', attempt, hover)
        approach = motion(hover, 1.0, u, 0.06 * u, 18, angle=yaw)
        if not active():
            return
        if approach is None:
            return
        if not approach.reached:
            # Do not descend diagonally from an unfinished lateral approach.
            approach = motion(hover, 1.0, u, 0.06 * u, 5)
            if approach is None or not approach.reached:
                return

        # Keep the exact grasp height and conservative final descent speed.
        descent = motion(g, 1.0, 0.3 * u, fine, 10)
        if not active():
            return
        if descent is None:
            return
        if not descent.reached:
            descent = motion(g, 1.0, 0.3 * u, fine, 3)
            if descent is None or not descent.reached:
                return
        jaws(True, 4)
        if not active():
            return
        lift = motion([g[0], g[1], high], -1.0, 0.4 * u, 0.04 * u, 12)
        if not active():
            return
        s = robo.state()
        print('lift verification', s.holding, s.steps_left)
        if s.holding:
            if lift is not None and not lift.reached:
                lift = motion([g[0], g[1], high], -1.0, 0.4 * u, 0.04 * u, 4)
                if not active():
                    return
                if lift is None or not lift.reached:
                    return
            acquired = robo.state().holding
            if acquired:
                break
        # On a miss the next empty-handed hover opens the jaws and uses a
        # fresh public grasp point, rather than carrying an ungrasped block.

    if not acquired or not active():
        return
    s = robo.state()
    p = s.place_point if s.place_point is not None else s.desired_goal
    destination = [p[0], p[1], high]
    print('deliver', destination, s.steps_left)

    # Keep the tested carrying speed. Reserve a release action, but do not
    # impose the original nine-step limit on longer source-to-goal distances.
    delivery = motion(destination, -1.0, 0.8 * u, fine, 50, reserve=1)
    if not active():
        return
    if delivery is None or not delivery.reached:
        print('Delivery not reached; refusing to drop short of the peg')
        return
    if not robo.state().holding:
        print('Grasp lost during delivery')
        return

    # Fixture placement: release at the original transport height. There is
    # deliberately no descent onto the peg and no post-success motion.
    jaws(False, 6)
    for settling in range(3):
        if not active():
            break
        jaws(False, 4)


transfer()
final_state = robo.state()
print('native outcome', final_state.success, 'steps', final_state.step,
      'remaining', final_state.steps_left, 'goal distance', final_state.goal_dist)
