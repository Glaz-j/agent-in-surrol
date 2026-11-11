handoff_ready = False
if active() and robo.state(1).holding:
    s0 = robo.state(0)
    handoff = np.array(s0.grasp_point)
    yaw = s0.object_yaw
    yaw += round((s0.tip_euler[2] - yaw) / math.pi) * math.pi
    m = robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(3, robo.state().steps_left))
    print(m)
    handoff_ready = m.reached