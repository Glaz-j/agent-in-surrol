def jaw(close, arm, count):
    if live():
        print(robo.set_gripper(close, arm=arm, steps=min(count, robo.state().steps_left)))