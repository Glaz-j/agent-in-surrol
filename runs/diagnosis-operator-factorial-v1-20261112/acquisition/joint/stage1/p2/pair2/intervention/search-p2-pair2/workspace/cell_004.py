print(robo.move_to(handoff1.tolist(), -1, arm=1, step_clip=0.035, max_steps=max(1, min(40, robo.state(arm=1).steps_left - 6, max(8, int(math.ceil(np.linalg.norm(np.asarray(handoff1) - np.asarray(robo.state(arm=1).tip_pos)) / 0.035)) + 2)))))
print(robo.state(0))
print(robo.state(1))