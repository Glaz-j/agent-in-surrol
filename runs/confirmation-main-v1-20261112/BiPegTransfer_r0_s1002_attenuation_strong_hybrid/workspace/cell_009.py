def grip_phase(close, arm, count):
    if active():
        print(robo.set_gripper(close, arm=arm, steps=min(count, robo.state().steps_left)))