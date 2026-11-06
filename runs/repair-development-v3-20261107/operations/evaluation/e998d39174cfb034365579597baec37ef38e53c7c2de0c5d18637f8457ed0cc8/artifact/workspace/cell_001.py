import math

def available():
    snapshot = robo.state(0)
    return not snapshot.terminated and not snapshot.truncated and snapshot.steps_left > 0

def move_arm(point, grip, arm, allowance, pitch=None):
    if not available():
        return None
    snapshot = robo.state(arm)
    return robo.move_to(list(point), gripper=grip, arm=arm,
                        target_pitch=pitch,
                        step_clip=0.5 * unit,
                        max_steps=min(allowance, snapshot.steps_left))

def command_jaw(closed, arm, allowance):
    if not available():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(allowance, robo.state(arm).steps_left))

def rendezvous(point0, point1, allowance, rotate):
    if not available():
        return None
    angle = -math.pi / 6 if rotate else None
    return robo.move_to_both(list(point0), -1.0, list(point1), 1.0,
                             target_angle0=angle, target_angle1=angle,
                             step_clip=0.5 * unit,
                             max_steps=min(allowance, robo.state(0).steps_left))

def run_needle_handoff():
    first = robo.state(0)
    second = robo.state(1)
    if not available():
        return
    if first.grasp_point is None or second.grasp_point is None:
        print('Missing grasp geometry; no unsupported motion.')
        return
    donor_target = list(first.grasp_point)
    receiver_hover = list(second.grasp_point)
    receiver_hover[0] += 0.0008 * first.world_scale
    receiver_hover[2] += 0.16 * unit
    pair = rendezvous(donor_target, receiver_hover, 15, True)
    print('rendezvous', pair)
    if not available():
        return
    if not pair.first.reached or not pair.second.reached:
        pair = rendezvous(donor_target, receiver_hover, 4, False)
        print('bounded positional correction', pair)
        if not available():
            return
        if not pair.first.reached or not pair.second.reached:
            print('Rendezvous not reached; retaining donor grip.')
            return

    live = robo.state(1)
    if live.grasp_point is None:
        return
    contact = list(live.grasp_point)
    contact[0] += 0.0008 * live.world_scale
    hover = list(contact)
    hover[2] += 0.16 * unit
    approach = move_arm(hover, 1.0, 1, 4, -math.pi / 6)
    print('live receiver hover', approach)
    if not available():
        return
    if not approach.reached:
        approach = move_arm(hover, 1.0, 1, 3)
        if not available() or not approach.reached:
            print('Receiver hover not reached; retaining donor grip.')
            return
    descent = move_arm(contact, 1.0, 1, 4, -math.pi / 6)
    print('vertical receiver descent', descent)
    if not available():
        return
    if not descent.reached:
        descent = move_arm(contact, 1.0, 1, 3)
        if not available() or not descent.reached:
            print('Receiver contact point not reached; retaining donor grip.')
            return
    if robo.state(1).steps_left < 12:
        print('Insufficient handoff budget; retaining donor grip.')
        return
    print('close receiver', command_jaw(True, 1, 4))
    if not available():
        return
    # Receiver holding is not expected while the donor constraint is active.
    print('release donor', command_jaw(False, 0, 2))
    if not available():
        return
    retreat = list(robo.state(0).tip_pos)
    retreat[0] -= 2.0 * unit
    print('donor negative-x retreat', move_arm(retreat, 1.0, 0, 6))
    if not available():
        return
    receiver = robo.state(1)
    print('handoff observation', receiver.holding, receiver.goal_dist, receiver.steps_left)
    if not receiver.holding:
        # One short vertical closed-jaw motion can complete lift activation.
        lift = list(receiver.tip_pos)
        lift[2] += 0.3 * unit
        print('receiver activation lift', move_arm(lift, -1.0, 1, 2))
        if not available():
            return
        receiver = robo.state(1)
        if not receiver.holding:
            print('Receiver grasp unconfirmed; not transporting an unheld needle.')
            return
    target = receiver.place_point
    if target is None:
        target = receiver.desired_goal
    delivery = move_arm(target, -1.0, 1, 12)
    print('receiver delivery', delivery)
    if not available():
        return
    receiver = robo.state(1)
    if receiver.holding and not delivery.reached:
        print('bounded delivery continuation', move_arm(target, -1.0, 1, 6))
    if not available():
        return
    receiver = robo.state(1)
    if receiver.holding:
        # Correct measured tool-to-tracked-point offset only after delivery.
        correction = [receiver.tip_pos[i] + receiver.desired_goal[i] - receiver.achieved_goal[i] for i in range(3)]
        print('tracked-point correction', move_arm(correction, -1.0, 1, 6))

unit = 0.01 * robo.state(0).world_scale
run_needle_handoff()
final_observation = robo.state(1)
print('native result', final_observation.success, final_observation.goal_dist,
      final_observation.step, final_observation.steps_left)
