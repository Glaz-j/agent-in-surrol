if running() and robo.state(0).holding:
    q = robo.state(0)
    planar_error = np.array(q.desired_goal[:2]) - np.array(q.object_pos[:2])
    if np.linalg.norm(planar_error) > 0.15 * unit and q.steps_left > 7:
        correction = np.array(q.tip_pos)
        correction[:2] += planar_error
        print('Placement correction', robo.move_to(correction, -1, arm=0, step_clip=0.7 * unit, max_steps=min(2, q.steps_left - 6)))
    if running():
        q = robo.state(0)
        print('Release and settle', robo.set_gripper(False, arm=0, steps=min(6, q.steps_left)))