if active() and robo.state(0).holding:
    donor = np.array(robo.state(1).tip_pos)
    donor[2] = ceiling
    move(donor, 1, 1, u, 3)
    a = robo.state(0)
    target = np.array(a.tip_pos)
    target[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
    move(target, -1, 0, 0.7 * u, 6)
    if active():
        a = robo.state(0)
        residual = np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
        if np.linalg.norm(residual) > 0.08 * u and a.steps_left > 7:
            target = np.array(a.tip_pos)
            target[:2] += residual
            move(target, -1, 0, 0.5 * u, 2)
        jaw(False, 0, 6)
print('Final native state', robo.state(0))
print('Native success:', robo.done)