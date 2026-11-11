print(robo.set_gripper(False, arm=0, steps=2))
ret = np.array(robo.state(0).tip_pos) + [-0.075, 0, 0]
print(robo.move_to(ret.tolist(), 1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.025 * 1.3), max_steps=4))
print(robo.state(0))
print(robo.state(1))