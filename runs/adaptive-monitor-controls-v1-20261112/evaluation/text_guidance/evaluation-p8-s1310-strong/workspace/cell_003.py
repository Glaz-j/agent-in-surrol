if budget[1]:
    receiver = robo.state(arm=0)
    handoff = list(receiver.grasp_point)
    move([handoff[0], handoff[1], safe_z], 1, 0, u, 3, receiver.object_yaw+math.pi)
    move(handoff, 1, 0, 0.4*u, 3)
    jaws(True, 0, 3)
    jaws(False, 1, 2)