if active() and robo.state(1).holding:
    receiver = robo.state(0)
    handoff = np.array(receiver.grasp_point)
    print(robo.move_to([handoff[0], handoff[1], hover_z], 1, arm=0, target_yaw=receiver.object_yaw + math.pi, step_clip=u, max_steps=min(3, robo.state().steps_left)))
    if active():
        handoff = np.array(robo.state(0).grasp_point)
        print(robo.move_to(handoff, 1, arm=0, step_clip=0.5 * u, max_steps=min(4, robo.state().steps_left)))
    if active():
        receiver = robo.state(0)
        if np.linalg.norm(np.array(receiver.tip_pos) - np.array(receiver.grasp_point)) < 0.15 * u:
            print(robo.set_gripper(True, arm=0, steps=min(3, receiver.steps_left)))