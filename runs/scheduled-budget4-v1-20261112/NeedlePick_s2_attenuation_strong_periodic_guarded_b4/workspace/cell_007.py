if not current.terminated and (not current.truncated) and current.holding:
    destination = np.array(current.place_point or current.desired_goal, dtype=float)
    print('Transport:', robo.move_to([float(destination[0]), float(destination[1]), transport_z], gripper=-1, step_clip=0.8 * unit, max_steps=min(7, current.steps_left)))
else:
    print('Transport skipped:', 'episode ended' if current.terminated or current.truncated else 'no confirmed grasp')