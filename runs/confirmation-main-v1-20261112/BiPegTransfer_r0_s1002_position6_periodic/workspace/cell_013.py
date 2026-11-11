if running() and handoff_closed:
    donor = robo.state(1)
    retreat = np.array(donor.tip_pos)
    retreat[2] = ceiling_z
    print('Donor upward clearance', robo.move_to(retreat, 1, arm=1, step_clip=unit, max_steps=min(2, donor.steps_left)))