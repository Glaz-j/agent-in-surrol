if active() and robo.state(0).holding:
    receiver = robo.state(0)
    dest = receiver.place_point
    print(robo.move_to([dest[0], dest[1], receiver.tip_pos[2]], -1, arm=0, step_clip=0.9 * u, max_steps=min(8, receiver.steps_left)))
    if active():
        print(robo.set_gripper(False, arm=0, steps=min(6, robo.state().steps_left)))