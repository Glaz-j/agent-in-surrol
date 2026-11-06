import math


def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(point, grip, arm, limit, pitch=None):
    if not active():
        return None
    remaining = robo.state(arm).steps_left
    return robo.move_to(list(point), gripper=grip, arm=arm,
                        target_pitch=pitch, step_clip=0.5*u,
                        max_steps=min(limit, remaining))


def jaws(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state(arm).steps_left))


def perform_handoff():
    if not active():
        return
    first = robo.state(0)
    second = robo.state(1)
    if first.grasp_point is None or second.grasp_point is None:
        print('Missing grasp geometry; no motion issued')
        return

    donor_target = list(first.grasp_point)
    receiver_hover = list(second.grasp_point)
    receiver_hover[2] += 0.16*u
    pair = robo.move_to_both(
        donor_target, -1.0, receiver_hover, 1.0,
        target_angle0=pitch_goal, target_angle1=pitch_goal,
        step_clip=0.5*u, max_steps=min(15, first.steps_left))
    print('Simultaneous approach', pair)
    if not active():
        return
    if not pair.first.reached:
        correction = travel(donor_target, -1.0, 0, 3, pitch_goal)
        print('Donor position correction', correction)
        if not active() or correction is None or not correction.reached:
            return

    # Use the API grasp target directly: no extra geometric offset.
    live = robo.state(1)
    if live.grasp_point is None:
        return
    receiving_point = list(live.grasp_point)
    hover = list(receiving_point)
    hover[2] += 0.16*u
    approach = travel(hover, 1.0, 1, 3, pitch_goal)
    print('Live receiver hover', approach)
    if not active() or approach is None:
        return
    if not approach.reached:
        approach = travel(hover, 1.0, 1, 3, pitch_goal)
        print('Hover position correction', approach)
        if not active() or approach is None or not approach.reached:
            return

    descent = travel(receiving_point, 1.0, 1, 3, pitch_goal)
    print('Vertical receiving approach', descent)
    if not active() or descent is None or not descent.reached:
        return
    # Reserve time for both jaw operations, separation, and delivery.
    if robo.state(1).steps_left < 18:
        print('Insufficient remaining budget for a controlled handoff')
        return
    print('Close receiver', jaws(True, 1, 4))
    if not active():
        return
    print('Release donor', jaws(False, 0, 2))
    if not active():
        return

    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0*u
    separation = travel(retreat, 1.0, 0, 6)
    print('Donor negative-x retreat', separation)
    if not active():
        return
    receiver = robo.state(1)
    print('Handoff holding', receiver.holding, 'steps left', receiver.steps_left)
    if not receiver.holding:
        print('Handoff not verified; do not transport with an empty jaw')
        return
    if separation is None or not separation.reached:
        separation = travel(retreat, 1.0, 0, 3)
        print('Complete donor separation', separation)
        if not active() or separation is None or not separation.reached:
            return

    for attempt in range(2):
        if not active():
            return
        receiver = robo.state(1)
        if not receiver.holding:
            print('Receiver lost holding during delivery')
            return
        destination = receiver.place_point
        if destination is None:
            destination = receiver.desired_goal
        result = travel(destination, -1.0, 1, 12)
        print('Delivery', result)
        # Native success is authoritative even when reached is False.
        if not active():
            return
        if result is None:
            return


initial = robo.state(0)
u = 0.01*initial.world_scale
pitch_goal = -math.pi/6
perform_handoff()
final_state = robo.state(1)
print('Native result', final_state.success, 'holding', final_state.holding,
      'goal distance', final_state.goal_dist, 'steps left', final_state.steps_left)
