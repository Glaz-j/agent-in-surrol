if active() and (not robo.state(1).holding):
    right = robo.state(1)
    move_one([right.tip_pos[0], right.tip_pos[1], ceiling], 1, 1, u, 3)
if active() and robo.state(0).holding:
    left = robo.state(0)
    delivery = np.array(left.tip_pos)
    delivery[:2] += np.array(left.desired_goal[:2]) - np.array(left.object_pos[:2])
    move_one(delivery, -1, 0, 0.7 * u, 9)
print('Delivery:', robo.state(0))