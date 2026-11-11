receiver_closed = False
if active() and robo.state(1).holding:
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    yaw = a.tip_euler[2] + ((a.object_yaw - a.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    print(robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, tol=0.04 * u, max_steps=min(3, a.steps_left)))
    if active():
        handoff = np.array(robo.state(0).grasp_point)
        arrival = move(handoff, 1, 0, 0.4 * u, 5, 0.02 * u)
        if active() and arrival is not None and (arrival.final_dist < 0.06 * u):
            jaw(True, 0, 3)
            receiver_closed = True