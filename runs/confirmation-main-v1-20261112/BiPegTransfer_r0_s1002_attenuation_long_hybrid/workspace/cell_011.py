if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    donor = np.array(b.tip_pos)
    donor[1] += 0.3 * u - a.grasp_point[1]
    donor[1] = min(donor[1], -0.1 * u)
    donor[2] = carry_z
    move_arm(donor, -1, 1, 0.7 * u, 8)
print('Midline', robo.state(0), robo.state(1))