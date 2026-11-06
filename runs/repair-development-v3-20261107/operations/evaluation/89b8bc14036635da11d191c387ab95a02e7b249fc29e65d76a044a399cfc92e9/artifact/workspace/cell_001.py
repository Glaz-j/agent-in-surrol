import math


def ongoing():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def motion(label, point, grip, speed, cap, reserve=0, angle=None):
    q = robo.state()
    if q.success or q.terminated or q.truncated:
        return None
    allowance = min(cap, q.steps_left - reserve)
    if allowance <= 0:
        print(label, 'not attempted: protected budget')
        return None
    result = robo.move_to(point, gripper=grip, target_yaw=angle,
                          step_clip=speed, max_steps=allowance)
    print(label, 'reached', result.reached, 'residual', result.final_dist,
          'angle_reached', result.angle_reached,
          'remaining', robo.state().steps_left)
    return result


def transfer_block():
    initial = robo.state()
    if not ongoing() or initial.grasp_point is None:
        return
    u = 0.01 * initial.world_scale
    g = list(initial.grasp_point)
    # Freeze the resting grasp height before lifting the object.
    high = min(g[2] + 3.5 * u,
               0.745 * initial.world_scale - 0.02 * u)
    hover_z = min(g[2] + 2.0 * u, high)
    angle = initial.object_yaw
    if angle is not None:
        current = initial.tip_euler[2]
        angle = current + (angle - current + math.pi / 2.0) % math.pi - math.pi / 2.0
    print('Plan: aligned hover, exact grasp, vertical lift, overhead delivery, release')
    approach = motion('hover', [g[0], g[1], hover_z],
                      1.0, u, 12, 24, angle)
    if not ongoing() or approach is None:
        return
    if not approach.reached:
        # Complete translation without repeatedly requesting rotation at a stalled pose.
        approach = motion('complete hover position', [g[0], g[1], hover_z],
                          1.0, u, 3, 24)
        if not ongoing() or approach is None or not approach.reached:
            return
    descent = motion('grasp descent', g, 1.0, 0.4 * u, 8, 20, angle)
    if not ongoing() or descent is None or not descent.reached:
        return
    if robo.state().steps_left < 20:
        print('Insufficient budget for a verified transfer')
        return
    closure = robo.set_gripper(True, steps=4)
    print('close', 'blocked', closure.jaws_blocked,
          'jaw', closure.jaw_opening_final)
    if not ongoing():
        return
    lifted = motion('lift', [g[0], g[1], high],
                    -1.0, 0.4 * u, 12, 6)
    if not ongoing():
        return
    q = robo.state()
    print('lift verification', q.holding)
    if lifted is None or not q.holding:
        print('No verified grasp; transport not attempted')
        return
    if not lifted.reached:
        if q.tip_pos[2] < g[2] + 2.5 * u:
            print('Lift did not reach safe transport clearance')
            return
        high = q.tip_pos[2]
    p = q.place_point
    if p is None:
        p = q.desired_goal
    target = [p[0], p[1], high]
    # Use remaining travel budget while protecting opening and settling time.
    carried = motion('transport', target, -1.0, 0.8 * u, 50, 6)
    if not ongoing():
        return
    if carried is None or not carried.reached:
        print('Delivery unverified; retaining the block rather than releasing short')
        return
    q = robo.state()
    if not q.holding:
        print('Grasp lost during transport; no delivery assumed')
        return
    # The block must fall onto the peg; do not descend onto the fixture.
    release = robo.set_gripper(False, steps=min(6, q.steps_left))
    print('release steps', release.steps_used,
          'native success', robo.state().success)
    if ongoing():
        robo.set_gripper(False, steps=min(4, robo.state().steps_left))


transfer_block()
final_state = robo.state()
print('Final native result:', final_state.success,
      'distance', final_state.goal_dist,
      'steps', final_state.step,
      'remaining', final_state.steps_left)
