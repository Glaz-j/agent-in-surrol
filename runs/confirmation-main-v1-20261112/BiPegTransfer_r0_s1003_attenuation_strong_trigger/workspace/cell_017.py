if running() and robo.state(0).holding:
    a = robo.state(0)
    destination = np.array(a.tip_pos)
    destination[:2] += np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
    motion(destination, -1, 0, max(1, a.steps_left - 3), u)
    if running():
        a = robo.state(0)
        error = np.array(a.desired_goal[:2]) - np.array(a.object_pos[:2])
        if np.linalg.norm(error) > 0.2 * u and a.steps_left > 4:
            destination = np.array(a.tip_pos)
            destination[:2] += error
            motion(destination, -1, 0, a.steps_left - 3, u)
        jaws(False, 0, min(6, robo.state(0).steps_left))
if running() and (not robo.state(0).holding) and (robo.state(0).goal_dist < 3 * u):
    jaws(False, 0, min(6, robo.state(0).steps_left))
print('Authoritative final state', robo.state(0), robo.state(1))