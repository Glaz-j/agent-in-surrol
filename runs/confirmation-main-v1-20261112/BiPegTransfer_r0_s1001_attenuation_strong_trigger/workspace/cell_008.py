if active():
    move(g, 1, 1, 0.3 * u, 3)
    jaw(True, 1, 3)
    if np.linalg.norm(np.array(robo.state(1).tip_pos) - g) > 0.12 * u:
        move(g, -1, 1, 0.3 * u, 2)
    move([g[0], g[1], high], -1, 1, 0.7 * u, 6)
print('After donor lift', robo.state(1))