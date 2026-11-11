if s1.holding and (not s1.terminated) and (not s1.truncated):
    print(robo.move_to([s1.tip_pos[0], handoff_y, high], -1, arm=1, step_clip=0.8 * u, max_steps=8))