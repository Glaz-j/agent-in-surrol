print(robo.set_gripper(False, arm=0, steps=max(1, min(2, robo.state().steps_left)) if robo.n_arms == 1 and 2 > 1 else 2))
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.1
print(robo.move_to(r0.tolist(), 1, arm=0, step_clip=0.5 * u, max_steps=6))
print(robo.state(0))
print(robo.state(1))