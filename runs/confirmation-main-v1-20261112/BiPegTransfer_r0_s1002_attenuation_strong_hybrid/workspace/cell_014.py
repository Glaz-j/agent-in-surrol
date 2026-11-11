if active() and robo.state(arm=0).holding:
    receiver = robo.state(arm=0)
    dest = receiver.place_point
    if dest is None:
        dest = receiver.desired_goal
    delivery = move_phase([dest[0], dest[1], receiver.tip_pos[2]], -1, 0, 0.7 * u, max(1, robo.state().steps_left - 6))
    if active() and delivery is not None and (delivery.reached or delivery.final_dist < 0.1 * u):
        grip_phase(False, 0, 6)
print('Final state', robo.state(arm=0))
print('Native success:', robo.done)