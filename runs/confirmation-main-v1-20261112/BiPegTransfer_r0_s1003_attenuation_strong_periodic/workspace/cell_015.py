if active() and robo.state(1).holding:
    a = robo.state(0)
    handoff_ready = np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point)) < 0.12 * u
    if handoff_ready:
        print('Close recipient', robo.set_gripper(True, arm=0, steps=min(3, a.steps_left)))