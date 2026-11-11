if not live.terminated and (not live.truncated) and live.holding:
    destination = np.array(live.place_point if live.place_point is not None else live.desired_goal, dtype=float)
    print('Transport:', robo.move_to([float(destination[0]), float(destination[1]), carry_z], gripper=-1, step_clip=0.8 * unit, max_steps=min(7, live.steps_left)))
    live = robo.state()
    if not live.terminated and (not live.truncated) and live.holding:
        corrected = np.array(live.tip_pos) + np.array(live.desired_goal) - np.array(live.achieved_goal)
        print('Goal correction:', robo.move_to(corrected.tolist(), gripper=-1, step_clip=0.4 * unit, max_steps=min(7, live.steps_left)))
else:
    print('Transport skipped: episode ended or grasp not attached.')