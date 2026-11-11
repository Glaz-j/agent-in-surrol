if okay and live():
    s1 = robo.state(1)
    move_checked([s1.tip_pos[0], -0.025, carry_z], -1, 1, 0.7 * u, 3)
    okay = robo.state(1).holding
if okay and live():
    s0 = robo.state(0)
    handoff = np.array(s0.grasp_point)
    angle = s0.object_yaw
    angle += round((s0.tip_euler[2] - angle) / math.pi) * math.pi
    r = move_checked([handoff[0], handoff[1], ceiling], 1, 0, u, 3, target_yaw=angle)
    okay = bool(r is not None and r.reached and robo.state(1).holding)