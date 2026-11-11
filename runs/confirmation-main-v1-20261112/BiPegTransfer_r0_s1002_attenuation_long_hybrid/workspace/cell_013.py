if active() and robo.state(0).holding:
    donor = robo.state(1)
    move_arm([donor.tip_pos[0], donor.tip_pos[1], ceiling], 1, 1, u, 2)
    receiver = robo.state(0)
    destination = receiver.place_point
    move_arm([destination[0], destination[1], receiver.tip_pos[2]], -1, 0, 0.7 * u, 6)
    if active() and robo.state(0).holding:
        receiver = robo.state(0)
        planar_error = np.linalg.norm(np.array(receiver.tip_pos[:2]) - np.array(destination[:2]))
        if planar_error < 0.15 * u:
            jaw(False, 0, 6)
print('Delivery', robo.state(0), robo.state(1))