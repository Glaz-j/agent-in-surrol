if active() and robo.state(1).holding:
    left = robo.state(0)
    right = robo.state(1)
    separation = np.array(left.grasp_point) - np.array(right.grasp_point)
    donor_target = np.array(right.tip_pos)
    donor_target[1] += -0.5 * separation[1] - right.grasp_point[1]
    move_one(donor_target, -1, 1, 0.7 * u, 9)
print('Midline:', robo.state(0), robo.state(1))