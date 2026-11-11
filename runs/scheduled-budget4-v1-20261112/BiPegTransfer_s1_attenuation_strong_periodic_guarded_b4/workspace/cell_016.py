def grip(close, arm, count):
    if active():
        r = robo.set_gripper(close, arm=arm, steps=min(count, robo.state().steps_left))
        print(r)
        return r