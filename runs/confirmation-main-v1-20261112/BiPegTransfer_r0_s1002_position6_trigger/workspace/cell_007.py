if active and (not robo.done):
    print(robo.move_to([source_grasp[0], source_grasp[1], transport_z], -1, arm=1, step_clip=0.91 * u, max_steps=6))
    s1 = robo.state(1)
    print(s1)
    active = s1.holding and (not s1.truncated)