print(robo.set_gripper(False, arm=0, steps=max(1, min(6, robo.state().steps_left)) if robo.n_arms == 1 else 6))
print(robo.state(0))