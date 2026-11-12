print(robo.set_gripper(False, arm=0, steps=max(1, min(6, robo.state(arm=0).steps_left))))
print(robo.state(0))