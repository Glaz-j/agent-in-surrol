if active:
    approach = robo.move_to(source.tolist(), 1, arm=1, step_clip=0.5 * u, max_steps=2)
    print('complete descent', approach)
    if not approach.reached:
        approach = robo.move_to(source.tolist(), -1, arm=1, step_clip=0.4 * u, max_steps=3)
        print('short closing approach', approach)
    active = np.linalg.norm(np.array(robo.state(1).tip_pos) - source) < 0.012
    print('grasp approach acceptable', active)