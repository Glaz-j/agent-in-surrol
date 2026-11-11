if active() and receiver_closed:
    jaw(False, 1, 2)
    if active():
        b = robo.state(1)
        move([b.tip_pos[0], b.tip_pos[1], ceiling], 1, 1, u, 3, 0.04 * u)
print('Receiver after handoff:', robo.state(0))
print('Donor after handoff:', robo.state(1))