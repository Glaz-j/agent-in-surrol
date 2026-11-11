if active() and handoff_ready:
    b = robo.state(1)
    print('Donor retreat upward', robo.move_to([b.tip_pos[0], b.tip_pos[1], ceiling], 1, arm=1, step_clip=u, tol=0.003, max_steps=min(2, b.steps_left)))
print('Handoff verification', robo.state(0), robo.state(1))