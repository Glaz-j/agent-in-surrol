if running() and (not robo.state(0).holding) and (not robo.state(1).holding):
    b = robo.state(1)
    pickup = np.array(b.grasp_point)
    transport_z = min(ceiling - 0.3 * u, pickup[2] + 2.5 * u)
    motion(pickup, 1, 1, 4, u, yaw_for(b))
    b = robo.state(1)
    if running() and np.linalg.norm(np.array(b.tip_pos) - np.array(b.grasp_point)) < 0.15 * u:
        jaws(True, 1, 2)
        b = robo.state(1)
        motion([b.tip_pos[0], b.tip_pos[1], transport_z], -1, 1, 3, u)
    print('Retry lift', robo.state(1))