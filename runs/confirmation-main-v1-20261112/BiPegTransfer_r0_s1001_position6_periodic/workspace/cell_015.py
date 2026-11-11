if active() and receiver_ready:
    b = robo.state(1)
    retreat = np.array(b.tip_pos)
    retreat[2] = ceiling
    print(robo.move_to(retreat, 1, arm=1, step_clip=u, max_steps=min(3, b.steps_left)))
print(robo.state(0))
print(robo.state(1))