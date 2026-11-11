if s0.holding and (not s0.terminated) and (not s0.truncated):
    destination = s0.place_point
    delivery_budget = max(1, s0.steps_left - 6)
    delivery = robo.move_to([destination[0], destination[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.7 * u, max_steps=min(10, delivery_budget))
    print('Delivery', delivery)
    s0 = robo.state(arm=0)
    if delivery.reached and (not s0.terminated) and (not s0.truncated):
        print(robo.set_gripper(False, arm=0, steps=min(6, s0.steps_left)))