if active() and robo.state(arm=1).holding:
    a = robo.state(arm=0)
    handoff = np.array(a.grasp_point)
    yaw = a.object_yaw
    if abs(math.atan2(math.sin(yaw + math.pi - a.tip_euler[2]), math.cos(yaw + math.pi - a.tip_euler[2]))) < abs(math.atan2(math.sin(yaw - a.tip_euler[2]), math.cos(yaw - a.tip_euler[2]))):
        yaw += math.pi
    print('Receiver hover', robo.move_to([handoff[0], handoff[1], hover_z], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(3, robo.state().steps_left)))
    if active():
        handoff = np.array(robo.state(arm=0).grasp_point)
        arrival = robo.move_to(handoff, 1, arm=0, step_clip=0.5 * u, max_steps=min(4, robo.state().steps_left))
        print('Receiver descent', arrival)
        if active() and arrival.final_dist < 0.06 * u:
            print('Close receiver', robo.set_gripper(True, arm=0, steps=min(3, robo.state().steps_left)))