if active() and robo.state(arm=0).holding:
    a = robo.state(arm=0)
    destination = a.place_point if a.place_point is not None else a.desired_goal
    allowance = max(1, a.steps_left - 6)
    print('Delivery', robo.move_to([destination[0], destination[1], a.tip_pos[2]], -1, arm=0, step_clip=0.7 * u, max_steps=min(7, allowance)))
    if active():
        print('Release onto fixture', robo.set_gripper(False, arm=0, steps=min(6, robo.state().steps_left)))