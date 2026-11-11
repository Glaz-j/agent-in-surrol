if active() and robo.state(1).holding:
    receiver = robo.state(0)
    handoff = np.array(receiver.grasp_point)
    hover = handoff.copy()
    hover[2] = ceiling
    angle = receiver.object_yaw + round((receiver.tip_euler[2] - receiver.object_yaw) / math.pi) * math.pi
    print('Receiver hover', robo.move_to(list(hover), 1, arm=0, target_yaw=angle, step_clip=u, max_steps=min(3, receiver.steps_left)))
    if active() and robo.state(1).holding:
        handoff = np.array(robo.state(0).grasp_point)
        move_arm(handoff, 1, 0, 0.5 * u, 3)
        if active() and np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) < 0.16 * u:
            jaw(True, 0, 3)
            jaw(False, 1, 2)
print('Handoff', robo.state(0), robo.state(1))