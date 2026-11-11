for attempt in range(3):
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left <= 0:
        break
    if not s.holding:
        print('Transport stopped: needle is not held.')
        break
    target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
    result = robo.move_to(target.tolist(), gripper=-1, step_clip=0.004 * s.world_scale, max_steps=min(8, s.steps_left))
    print('Goal transport:', result)