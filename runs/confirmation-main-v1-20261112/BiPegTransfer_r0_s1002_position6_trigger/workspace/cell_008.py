if active and (not robo.done):
    print(robo.move_to([source_grasp[0], -0.5 * u, transport_z], -1, arm=1, step_clip=0.91 * u, max_steps=8))
    s0 = robo.state(0)
    s1 = robo.state(1)
    print(s0)
    print(s1)
    active = s1.holding and (not s1.truncated)