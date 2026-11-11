def transfer():
    high = None
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 22:
                break
            jaws(False, 2)
        high = acquire()
        if not active():
            return
        if high is not None and robo.state().holding:
            break
    if not active() or high is None or not robo.state().holding:
        print('No verified lifted grasp', robo.state())
        return
    # Preserve the pre-grasp lift height: a held grasp_point already rises.
    s = robo.state()
    p = s.place_point if s.place_point is not None else s.desired_goal
    target = [p[0], p[1], high]
    arrived = False
    for correction in range(3):
        if not active():
            return
        if not robo.state().holding:
            break
        s = robo.state()
        distance = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
        allowance = int(math.ceil(distance / (0.8 * u))) + 3
        result = travel(target, -1.0, 0.8 * u, 0.02 * u,
                        allowance, reserve=1)
        if not active():
            return
        if result is None:
            break
        if result.reached:
            arrived = True
            break
    if arrived and active() and robo.state().holding:
        # Peg placement is a release at transport height, not a descent.
        jaws(False, 6)
        while active():
            jaws(False, min(4, robo.state().steps_left))
    else:
        print('Delivery not verified; refusing a premature drop', robo.state())

transfer()
final_state = robo.state()
print('Native success:', final_state.success, 'simulator steps:', final_state.step,
      'steps remaining:', final_state.steps_left, 'goal distance:', final_state.goal_dist)
travel_total = 0.0
previous_tip = robo.state(step=0).tip_pos
for index in range(1, final_state.step + 1):
    current_tip = robo.state(step=index).tip_pos
    travel_total += math.sqrt(sum([(current_tip[j] - previous_tip[j]) ** 2 for j in range(3)]))
    previous_tip = current_tip
print('Actual tip travel in world units:', travel_total)