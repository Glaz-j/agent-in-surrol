if running() and delivery_ready and robo.state(0).holding:
    receiver = robo.state(0)
    error_xy = np.array(receiver.desired_goal[:2]) - np.array(receiver.achieved_goal[:2])
    if np.linalg.norm(error_xy) > 0.006 and receiver.steps_left > 6:
        corrected = np.array(receiver.tip_pos)
        corrected[:2] += error_xy
        print(robo.move_to(corrected.tolist(), gripper=-1, arm=0, step_clip=0.4 * unit, max_steps=min(2, receiver.steps_left - 6)))
    if running() and robo.state(0).holding:
        print(robo.set_gripper(False, arm=0, steps=min(6, robo.state(0).steps_left)))