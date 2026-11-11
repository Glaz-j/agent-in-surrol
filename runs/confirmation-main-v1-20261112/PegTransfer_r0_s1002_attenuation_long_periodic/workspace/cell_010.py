if not s.terminated and (not s.truncated) and s.holding:
    p = s.place_point
    print('Transport:', robo.move_to([p[0], p[1], s.tip_pos[2]], gripper=-1, step_clip=0.8 * u, max_steps=min(9, max(1, s.steps_left - 6))))
else:
    print('Transport not attempted:', s)