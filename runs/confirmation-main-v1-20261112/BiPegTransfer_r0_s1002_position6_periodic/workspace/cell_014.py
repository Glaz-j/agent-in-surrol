if running() and robo.state(0).holding:
    q = robo.state(0)
    destination = np.array(q.tip_pos)
    destination[:2] += np.array(q.desired_goal[:2]) - np.array(q.object_pos[:2])
    available = max(1, min(7, q.steps_left - 6))
    print('Deliver with measured block offset', robo.move_to(destination, -1, arm=0, step_clip=0.7 * unit, max_steps=available))