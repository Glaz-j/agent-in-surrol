receiver_ready = False
if active() and robo.state(1).holding:
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = ceiling
    yaw = a.object_yaw
    yaw += round((a.tip_euler[2] - yaw) / np.pi) * np.pi
    result = robo.move_to(hover, 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(4, a.steps_left))
    print(result)
    if active() and result.reached:
        handoff = np.array(robo.state(0).grasp_point)
        result = robo.move_to(handoff, 1, arm=0, step_clip=0.4 * u, max_steps=min(5, robo.state(0).steps_left))
        print(result)
        receiver_ready = result.reached