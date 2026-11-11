if s0.holding and (not s0.terminated) and (not s0.truncated):
    print(robo.move_to([s1.tip_pos[0], s1.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=2))
    s0 = robo.state(0)
    dest = s0.place_point
    if not s0.terminated and (not s0.truncated):
        print(robo.move_to([dest[0], dest[1], s0.tip_pos[2]], -1, arm=0, step_clip=0.8 * u, max_steps=min(8, max(1, s0.steps_left - 5))))