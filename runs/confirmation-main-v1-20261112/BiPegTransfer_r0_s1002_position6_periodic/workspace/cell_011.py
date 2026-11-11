if running() and robo.state(1).holding:
    q = robo.state(0)
    error = np.linalg.norm(np.array(q.tip_pos) - np.array(q.grasp_point))
    print('Receiver grasp error', error)
    if error < 0.08 * unit:
        print('Receiver close', robo.set_gripper(True, arm=0, steps=min(3, q.steps_left)))
        handoff_closed = True
        if running():
            print('Donor release', robo.set_gripper(False, arm=1, steps=min(2, robo.state().steps_left)))