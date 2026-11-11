def jaw(close, arm, steps):
    if active():
        r = robo.set_gripper(close, arm=arm, steps=min(steps, robo.state().steps_left))
        print('jaw', arm, r)
        return r