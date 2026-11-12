print(robo.set_gripper(False, arm=0, steps=2))
r0 = np.array(robo.state(0).tip_pos)
r0[0] -= 0.075
print(robo.move_to(r0.tolist(), 1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=5))
print(robo.state(0))
print(robo.state(1))