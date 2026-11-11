if active() and robo.state(0).holding:
    b = robo.state(1)
    retreat = [b.tip_pos[0], b.tip_pos[1], ceiling]
    print(robo.move_to(retreat, 1, arm=1, step_clip=u, max_steps=2))
    if active():
        a = robo.state(0)
        destination = a.place_point if a.place_point is not None else a.desired_goal
        transport = [destination[0], destination[1], a.tip_pos[2]]
        allowance = max(1, min(7, a.steps_left - 6))
        print(robo.move_to(transport, -1, arm=0, step_clip=0.7 * u, max_steps=allowance))