if can_deliver and (not s.terminated) and (not s.truncated):
    print('Release:', robo.set_gripper(False, steps=min(6, s.steps_left)))
    s = robo.state()
    if not s.terminated and (not s.truncated):
        print('Settle:', robo.set_gripper(False, steps=min(4, s.steps_left)))