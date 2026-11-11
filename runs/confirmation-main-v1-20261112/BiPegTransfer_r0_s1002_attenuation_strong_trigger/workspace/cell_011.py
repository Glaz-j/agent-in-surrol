def transfer_jaw(closed, arm, count):
    if active_transfer() and count > 0:
        r = robo.set_gripper(closed, arm=arm, steps=min(count, robo.state(0).steps_left))
        print('jaw', arm, r)