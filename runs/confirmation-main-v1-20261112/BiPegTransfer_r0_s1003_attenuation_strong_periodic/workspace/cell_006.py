if active() and (not s1.holding):
    print('Short closing descent', robo.move_to(g.tolist(), -1, arm=1, step_clip=0.4 * u, max_steps=min(3, robo.state().steps_left)))