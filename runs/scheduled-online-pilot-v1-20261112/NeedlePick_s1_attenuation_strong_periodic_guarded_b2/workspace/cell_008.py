for attempt in range(3):
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left <= 0:
        break
    if not s.holding:
        print('Delivery stopped: needle no longer held.')
        break
    target = [float(s.tip_pos[i] + s.desired_goal[i] - s.achieved_goal[i]) for i in range(3)]
    result = robo.move_to(target, gripper=-1, step_clip=0.004 * s.world_scale, max_steps=min(5, s.steps_left))
    print('Tracked-point correction:', result)