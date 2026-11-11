if active() and robo.state().holding:
    q = robo.state()
    goal = np.array(q.place_point if q.place_point is not None else q.desired_goal, dtype=float)
    print('Transport:', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=0.8 * u, max_steps=min(6, q.steps_left)))