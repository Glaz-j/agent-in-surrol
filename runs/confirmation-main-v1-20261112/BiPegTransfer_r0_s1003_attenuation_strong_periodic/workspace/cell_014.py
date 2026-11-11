if active() and robo.state(1).holding:
    a = robo.state(0)
    print('Recipient descent', robo.move_to(list(a.grasp_point), 1, arm=0, step_clip=0.5 * u, max_steps=min(4, a.steps_left)))