if active() and robo.state(1).holding:
    left = robo.state(0)
    handoff = np.array(left.grasp_point)
    hover = handoff.copy()
    hover[2] = ceiling
    yaw = left.object_yaw
    error = (yaw - left.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    yaw = left.tip_euler[2] + error
    move_one(hover, 1, 0, u, 4, yaw)
    if active():
        handoff = np.array(robo.state(0).grasp_point)
        move_one(handoff, 1, 0, 0.5 * u, 4)
    if active() and np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) < 0.08 * u:
        jaws(True, 0, 3)
        jaws(False, 1, 2)
print('Handoff:', robo.state(0), robo.state(1))