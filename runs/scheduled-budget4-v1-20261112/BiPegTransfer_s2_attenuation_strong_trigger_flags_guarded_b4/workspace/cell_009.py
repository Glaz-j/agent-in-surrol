if active and (not robo.done):
    handoff = np.array(robo.state(0).grasp_point, dtype=float)
    descent = robo.move_to(handoff.tolist(), 1, arm=0, step_clip=0.4 * u, max_steps=4)
    print('receiver descent', descent)
    active = descent.reached
    if active:
        print('receiver close', robo.set_gripper(True, arm=0, steps=3))
        print('donor release', robo.set_gripper(False, arm=1, steps=2))
        right = robo.state(1)
        print('donor retreat upward', robo.move_to([right.tip_pos[0], right.tip_pos[1], 0.745 * right.world_scale], 1, arm=1, step_clip=u, max_steps=2))
        left = robo.state(0)
        print('handoff verification', left)
        active = left.holding and (not left.truncated)