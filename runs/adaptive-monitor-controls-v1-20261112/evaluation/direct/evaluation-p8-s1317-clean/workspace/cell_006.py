if not (r.terminated or r.truncated):
    r = robo.set_gripper(False, arm=0, steps=6)