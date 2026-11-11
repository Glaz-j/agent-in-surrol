if handoff_ready and active():
    grip_phase(True, 0, 3)
    grip_phase(False, 1, 2)
    donor = robo.state(arm=1)
    move_phase([donor.tip_pos[0], donor.tip_pos[1], ceiling], 1, 1, u, 2)
print('Handoff state', robo.state(arm=0))