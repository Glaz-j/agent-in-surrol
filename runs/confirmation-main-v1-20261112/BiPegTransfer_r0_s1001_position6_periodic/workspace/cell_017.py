if active() and robo.state(0).holding:
    a = robo.state(0)
    correction = np.array(a.desired_goal) - np.array(a.achieved_goal)
    if np.linalg.norm(correction[:2]) > 0.003 and a.steps_left > 7:
        destination = np.array(a.tip_pos)
        destination[:2] += correction[:2]
        print(robo.move_to(destination, -1, arm=0, step_clip=0.4 * u, max_steps=min(3, a.steps_left - 6)))