if active() and (not s1.holding):
    jaw(True, 1, 3)
    move_arm([g[0], g[1], carry_z], -1, 1, 0.9 * u, 5)
print('Pickup', robo.state(1))