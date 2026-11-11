if active() and robo.state(0).jaw_opening < 0.5:
    print(robo.set_gripper(False, arm=1, steps=min(2, robo.state().steps_left)))
    if active():
        donor = robo.state(1)
        print(robo.move_to([donor.tip_pos[0], donor.tip_pos[1], hover_z], 1, arm=1, step_clip=u, max_steps=min(2, donor.steps_left)))