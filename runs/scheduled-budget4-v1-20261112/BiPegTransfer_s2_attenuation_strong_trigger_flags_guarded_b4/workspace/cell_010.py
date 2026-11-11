if active and (not robo.done):
    left = robo.state(0)
    dest = left.place_point
    reserve = 5
    budget = min(7, max(0, left.steps_left - reserve))
    if budget:
        delivery = robo.move_to([dest[0], dest[1], left.tip_pos[2]], -1, arm=0, step_clip=0.7 * u, max_steps=budget)
        print('delivery', delivery)
        left = robo.state(0)
        if not (left.terminated or left.truncated) and delivery.reached:
            print('release and settle', robo.set_gripper(False, arm=0, steps=min(6, left.steps_left)))