if active() and handoff_ready and robo.state(1).holding:
    handoff = np.array(robo.state(0).grasp_point)
    m = robo.move_to(handoff, 1, arm=0, step_clip=0.5 * u, max_steps=min(4, robo.state().steps_left))
    print(m)
    if active() and (m.reached or m.final_dist < 0.04 * u):
        print(robo.set_gripper(True, arm=0, steps=min(3, robo.state().steps_left)))
        receiver_closed = True