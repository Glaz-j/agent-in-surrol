if not s.terminated and (not s.truncated) and (not s.holding) and (s.steps_left >= 22):
    print('Retry open:', robo.set_gripper(False, steps=2))
    s = robo.state()
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    print('Retry approach:', robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=0.5 * u, max_steps=8))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Retry close:', robo.set_gripper(True, steps=min(4, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Retry lift:', robo.move_to([g[0], g[1], high], gripper=-1, step_clip=0.4 * u, max_steps=min(10, s.steps_left)))