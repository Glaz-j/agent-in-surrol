if active and (not robo.done):
    print('source close', robo.set_gripper(True, arm=1, steps=2))
    print('source lift', robo.move_to([source[0], source[1], carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=6))
    right = robo.state(1)
    print('lift verification', right)
    active = right.holding and (not right.truncated)