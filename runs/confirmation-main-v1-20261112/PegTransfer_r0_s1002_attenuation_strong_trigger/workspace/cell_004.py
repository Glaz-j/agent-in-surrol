if not s.terminated and (not s.truncated):
    approach = robo.move_to(g, gripper=1, step_clip=0.3 * u, max_steps=3)
    print('Final open approach:', approach)
    s = robo.state()
    if not s.terminated and (not s.truncated) and (not approach.reached):
        print('Bounded closing approach:', robo.move_to(g, gripper=-1, step_clip=0.3 * u, max_steps=3))