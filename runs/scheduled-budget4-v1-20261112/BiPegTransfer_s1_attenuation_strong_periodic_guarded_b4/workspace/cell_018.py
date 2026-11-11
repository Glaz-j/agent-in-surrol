if ready and active():
    target = robo.state(0).grasp_point
    r = move(target, 1, 0, 0.4 * u, 4)
    ready = r is not None and r.reached
    if ready and active():
        grip(True, 0, 3)
        grip(False, 1, 1)
    print(robo.state(0))