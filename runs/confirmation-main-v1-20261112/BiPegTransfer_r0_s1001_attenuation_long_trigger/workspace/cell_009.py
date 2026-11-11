if active() and (not robo.state(1).holding):
    move(initial_grasp, 1, 1, 0.3 * u, 1, 0.02 * u)
    jaw(True, 1, 3)
    move([initial_grasp[0], initial_grasp[1], carry_z], -1, 1, 0.7 * u, 6, 0.04 * u)
print('Source grasp after lift:', robo.state(1))