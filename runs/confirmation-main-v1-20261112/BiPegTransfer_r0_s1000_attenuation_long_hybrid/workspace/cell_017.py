if active() and receiver_closed:
    s1 = robo.state(1)
    print(robo.move_to([s1.tip_pos[0], s1.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=min(2, robo.state().steps_left)))
print(robo.state(0))