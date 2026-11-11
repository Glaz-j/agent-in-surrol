if okay and live():
    s1 = robo.state(1)
    move_checked([s1.tip_pos[0], s1.tip_pos[1], carry_z], -1, 1, 0.7 * u, 5)
    print(robo.state(1))
    okay = robo.state(1).holding
    if not okay:
        print('No attachment after lift; transport withheld.')