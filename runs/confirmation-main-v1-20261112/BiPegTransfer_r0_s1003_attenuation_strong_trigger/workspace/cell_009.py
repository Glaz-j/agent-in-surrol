if active() and (not robo.state(1).holding):
    q = robo.state(1)
    initial_grasp = np.array(q.grasp_point)
    carry_z = min(initial_grasp[2] + 3.0 * unit, ceiling)
    move(initial_grasp, -1, 1, 0.3 * unit, 3)
    grip(True, 1, 2)
    move([initial_grasp[0], initial_grasp[1], carry_z], -1, 1, 0.7 * unit, 5)
print('Lift verification', robo.state(1))