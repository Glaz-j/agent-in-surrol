if active() and robo.state(0).holding:
    a = robo.state(0)
    error = np.array(a.desired_goal[:2]) - np.array(a.achieved_goal[:2])
    if np.linalg.norm(error) > 0.18 * u and a.steps_left > 5:
        target = [a.tip_pos[0] + error[0], a.tip_pos[1] + error[1], a.tip_pos[2]]
        print('Live XY correction', robo.move_to(target, -1, arm=0, step_clip=0.5 * u, tol=0.002, max_steps=min(2, a.steps_left - 4)))