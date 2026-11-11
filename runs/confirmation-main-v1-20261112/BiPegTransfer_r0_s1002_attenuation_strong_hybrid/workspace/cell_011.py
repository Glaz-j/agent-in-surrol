move_phase([g[0], g[1], carry_z], -1, 1, 0.9 * u, 6)
print('After lift', robo.state(arm=1))
source_holding = robo.state(arm=1).holding
if source_holding and active():
    move_phase([g[0], handoff_y, carry_z], -1, 1, 0.7 * u, 8)
print('After carry', robo.state(arm=1))