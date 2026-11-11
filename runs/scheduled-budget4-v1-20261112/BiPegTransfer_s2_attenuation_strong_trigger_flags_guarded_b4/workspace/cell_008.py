if active and (not robo.done):
    right = robo.state(1)
    print('carry to handoff', robo.move_to([right.tip_pos[0], -0.025, carry_z], -1, arm=1, step_clip=0.7 * u, max_steps=8))
    left = robo.state(0)
    right = robo.state(1)
    active = right.holding and (not right.truncated)
    if active:
        handoff = np.array(left.grasp_point, dtype=float)
        hover_z = min(0.745 * left.world_scale, handoff[2] + 0.8 * u)
        yaw = left.object_yaw
        yaw += round((left.tip_euler[2] - yaw) / math.pi) * math.pi
        print('receiving hover', robo.move_to([handoff[0], handoff[1], hover_z], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=3))
        left = robo.state(0)
        active = np.linalg.norm(np.array(left.tip_pos[:2]) - handoff[:2]) < 0.004
    print('handoff readiness', active, robo.state(0), robo.state(1))