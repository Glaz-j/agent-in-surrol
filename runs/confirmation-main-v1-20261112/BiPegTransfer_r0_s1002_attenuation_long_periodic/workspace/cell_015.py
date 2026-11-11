if active() and ready:
    s1 = robo.state(1)
    print('retreat donor', robo.move_to([s1.tip_pos[0], s1.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=budget(2)))
    ready = robo.state(0).holding
print('receiver holding', robo.state(0))