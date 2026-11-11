if active() and robo.state(0).holding:
    left = robo.state(0)
    error_xy = np.array(left.desired_goal[:2]) - np.array(left.object_pos[:2])
    if np.linalg.norm(error_xy) > 0.1 * u and left.steps_left > 7:
        correction = np.array(left.tip_pos)
        correction[:2] += error_xy
        move_one(correction, -1, 0, 0.7 * u, 2)
    jaws(False, 0, 6)
result = robo.state(0)
print('Final simulator state:', result)
print('Success:', result.success, 'Steps remaining:', result.steps_left)