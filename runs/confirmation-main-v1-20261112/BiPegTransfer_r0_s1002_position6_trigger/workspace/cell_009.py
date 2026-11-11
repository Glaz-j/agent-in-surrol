if active and (not robo.done):
    s0 = robo.state(0)
    handoff = np.array(s0.grasp_point)
    print(robo.move_to([handoff[0], handoff[1], hover_z], 1, arm=0, target_yaw=s0.object_yaw + math.pi, step_clip=u, max_steps=3))
    if not robo.state(0).truncated and (not robo.done):
        handoff = np.array(robo.state(0).grasp_point)
        approach = robo.move_to(handoff, 1, arm=0, step_clip=0.52 * u, max_steps=3)
        print(approach)
        active = approach.final_dist < 0.08 * u and robo.state(1).holding and (not approach.truncated)